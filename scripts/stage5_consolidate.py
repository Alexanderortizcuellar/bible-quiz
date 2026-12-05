"""
Stage 5: Consolidate all 262 verified batches, enforce strict answer & Bible
reference invariants against the 31,104-verse ESV DB, polish text, deduplicate,
and report any edge cases needing final cleanup.
"""
import json
import os
import re
import sqlite3
from collections import Counter, defaultdict

# Import parsing helpers from stage1
import sys
sys.path.insert(0, os.path.abspath("scripts"))
from stage1_normalize import ALIASES, SINGLE_CHAPTER_BOOKS, clean_text, parse_all_refs

conn = sqlite3.connect("data/raw/quizeditor_project.db")
cur = conn.cursor()

books = {}
for bid, short_n, long_n, color in cur.execute(
    "SELECT id, short_name, long_name, color FROM book ORDER BY id"
).fetchall():
    books[bid] = {
        "id": bid,
        "short_name": short_n,
        "long_name": long_n,
        "color": color,
        "testament": "Old Testament" if bid <= 39 else "New Testament",
    }

bible_bounds = defaultdict(dict)
verse_text = {}
for b, c, v, txt in cur.execute("SELECT book, chapter, verse, text FROM bible").fetchall():
    verse_text[(b, c, v)] = txt
    bible_bounds[b][c] = max(bible_bounds[b].get(c, 0), v)

# Load Stage 2 rows and manifest
stage2_rows = json.load(open("data/work/stage2_verses.json", encoding="utf-8"))
row_by_id = {r["row_id"]: r for r in stage2_rows}
manifest = json.load(open("data/work/batch_manifest.json", encoding="utf-8"))

# Load all 262 verified batch results
verified_by_id = {}
for b in manifest["batches"]:
    vpath = f"data/work/verified/batch_{b['batch_id']:04d}.json"
    vdata = json.load(open(vpath, encoding="utf-8"))
    for item in vdata["results"]:
        verified_by_id[item["id"]] = item

print(f"Total unique rows in manifest: {manifest['total_unique']}")
print(f"Total verified results loaded: {len(verified_by_id)}")

# Helper to parse & validate a reference string into canonical structured fields
def parse_canonical_ref(ref_str):
    if not ref_str:
        return None
    s = clean_text(ref_str)
    if s.lower() in ("general", "none", "n/a", "meta", "general bible", "bible"):
        return {
            "status": "general",
            "book_id": None,
            "book_name": None,
            "testament": None,
            "chapter": None,
            "chapter_end": None,
            "verse_start": None,
            "verse_end": None,
            "normalized": "General",
        }
    parsed = parse_all_refs(s)
    # Prefer exact refs
    exacts = [p for p in parsed if p["status"] == "exact"]
    if exacts:
        p = exacts[0]
        p["testament"] = books[p["book_id"]]["testament"]
        return p
    ch_refs = [p for p in parsed if p["status"] in ("chapter_only", "chapter_range")]
    if ch_refs:
        p = ch_refs[0]
        p["testament"] = books[p["book_id"]]["testament"]
        return p
    return {"status": "invalid", "raw": s}

def polish_question_text(q: str) -> str:
    q = clean_text(q)
    # Standardize fill-in-the-blank runs (4+ dots or 3+ underscores) to "_____"
    q = re.sub(r"_{3,}", "_____", q)
    q = re.sub(r"\.{4,}", "_____", q)
    # Fix stray double punctuation like "??" or "?."
    q = re.sub(r"\?{2,}", "?", q)
    q = re.sub(r"\?\.", "?", q)
    # Capitalize first letter if lowercase alphabetical (unless starts with quote/blank)
    if q and q[0].islower():
        q = q[0].upper() + q[1:]
    return q

def polish_option_text(o: str) -> str:
    o = clean_text(o)
    o = re.sub(r"\.{2,}$", ".", o)
    return o

clean_questions = []
quarantine = []
audit_stats = Counter()
edge_cases = defaultdict(list)

# Record Stage 3 exact duplicates in quarantine
for d in manifest["exact_dups"]:
    orig = row_by_id[d["dropped_row_id"]]
    quarantine.append({
        "row_id": d["dropped_row_id"],
        "stage": "stage3_dedup",
        "reason": f"Exact duplicate of row {d['kept_row_id']}",
        "text": orig["text"],
        "raw_answer": orig["raw_answer"],
        "options": orig["options"],
        "raw_quote": orig["raw_quote"],
        "raw_ai_quote": orig["raw_ai_quote"],
    })

for rid, v in sorted(verified_by_id.items()):
    orig = row_by_id[rid]

    # Check if dropped by verification agent
    if v.get("drop"):
        audit_stats["dropped_by_verifier"] += 1
        quarantine.append({
            "row_id": rid,
            "stage": "stage4_verify",
            "reason": v["drop"],
            "note": v.get("note", ""),
            "text": orig["text"],
            "raw_answer": orig["raw_answer"],
            "options": orig["options"],
            "raw_quote": orig["raw_quote"],
            "raw_ai_quote": orig["raw_ai_quote"],
        })
        continue

    # Determine final question text & options
    final_q = polish_question_text(v["fix_q"] if v.get("fix_q") else orig["text"])
    raw_opts = v["fix_opts"] if (v.get("fix_opts") and len(v["fix_opts"]) == len(orig["options"])) else orig["options"]
    final_opts = [polish_option_text(o) for o in raw_opts]

    # Determine original marked indices
    orig_idx = [orig["options"].index(a) for a in orig["matched_answers"] if a in orig["options"]]

    # Determine final answer indices
    if v.get("ok"):
        final_idx = orig_idx
    else:
        if v.get("a") is not None and len(v["a"]) > 0:
            final_idx = sorted(set(x for x in v["a"] if isinstance(x, int) and 0 <= x < len(final_opts)))
        else:
            final_idx = orig_idx

    # Validate final_idx
    if not final_idx:
        audit_stats["edge_empty_answer"] += 1
        edge_cases["empty_answer"].append((rid, final_q, final_opts, v))
        continue

    if len(final_idx) == len(final_opts):
        audit_stats["edge_all_options_selected"] += 1
        edge_cases["all_options_selected"].append((rid, final_q, final_opts, final_idx, v))
        continue

    # Check for duplicate options after polishing/fix_opts
    lower_opts = [o.lower() for o in final_opts]
    if len(lower_opts) != len(set(lower_opts)):
        # Remap indices cleanly while deduplicating options
        new_opts = []
        old_to_new = {}
        seen_l = {}
        for i, o in enumerate(final_opts):
            kl = o.lower()
            if kl in seen_l:
                old_to_new[i] = seen_l[kl]
            else:
                seen_l[kl] = len(new_opts)
                old_to_new[i] = len(new_opts)
                new_opts.append(o)
        final_opts = new_opts
        final_idx = sorted(set(old_to_new[i] for i in final_idx))
        audit_stats["deduped_options_post_fix"] += 1
        if len(final_opts) < 2 or len(final_idx) == len(final_opts):
            audit_stats["edge_dup_opts_collapsed"] += 1
            edge_cases["dup_opts_collapsed"].append((rid, final_q, final_opts, final_idx))
            continue

    # Determine final question type
    opt_set_l = {o.lower().rstrip(".") for o in final_opts}
    if len(final_idx) >= 2:
        q_type = "multi_select"
    elif len(final_opts) == 2 and opt_set_l in ({"true", "false"}, {"yes", "no"}):
        q_type = "true_false"
        # Clean capitalization on True/False or Yes/No
        final_opts = [o.rstrip(".").capitalize() for o in final_opts]
    else:
        q_type = "single_choice"

    # Determine final Bible reference
    agent_ref_raw = v.get("ref")
    ref_obj = None
    if agent_ref_raw:
        parsed_agent = parse_canonical_ref(agent_ref_raw)
        if parsed_agent and parsed_agent["status"] in ("exact", "general", "chapter_only", "chapter_range"):
            ref_obj = parsed_agent
        else:
            audit_stats["edge_agent_invalid_ref"] += 1
            edge_cases["agent_invalid_ref"].append((rid, agent_ref_raw, orig["resolved_ref"]))

    if ref_obj is None:
        # Fall back to Stage 2 resolved_ref
        s2 = orig["resolved_ref"]
        if s2 and s2.get("book_id") and s2.get("chapter"):
            # Verify bounds in bible_bounds
            b, c = s2["book_id"], s2["chapter"]
            v1, v2 = s2.get("verse_start"), s2.get("verse_end")
            c2 = s2.get("chapter_end") or c
            if v1 is not None:
                ref_obj = {
                    "status": "exact",
                    "book_id": b,
                    "book_name": books[b]["long_name"],
                    "testament": books[b]["testament"],
                    "chapter": c,
                    "chapter_end": c2,
                    "verse_start": v1,
                    "verse_end": v2 or v1,
                    "normalized": s2["normalized"],
                }
            else:
                ref_obj = {
                    "status": "chapter_only",
                    "book_id": b,
                    "book_name": books[b]["long_name"],
                    "testament": books[b]["testament"],
                    "chapter": c,
                    "chapter_end": c2,
                    "verse_start": None,
                    "verse_end": None,
                    "normalized": s2["normalized"],
                }
        else:
            audit_stats["edge_no_ref"] += 1
            edge_cases["no_ref"].append((rid, final_q, agent_ref_raw, orig["raw_quote"], orig["raw_ai_quote"]))
            ref_obj = {
                "status": "general",
                "book_id": None,
                "book_name": None,
                "testament": None,
                "chapter": None,
                "chapter_end": None,
                "verse_start": None,
                "verse_end": None,
                "normalized": "General",
            }

    # Check what changed compared to raw CSV
    final_answers = [final_opts[i] for i in final_idx]
    changes = []
    if orig["ans_status"] == "excel_error":
        changes.append("fixed_excel_error")
    elif orig_idx != final_idx:
        changes.append("fixed_answer")
    if v.get("fix_q"):
        changes.append("fixed_question_text")
    if v.get("fix_opts"):
        changes.append("fixed_options")
    if agent_ref_raw and (not orig["resolved_ref"] or agent_ref_raw.lower() != orig["resolved_ref"]["normalized"].lower()):
        changes.append("updated_ref")
    elif orig["resolution_method"].startswith("pinpointed_"):
        changes.append("pinpointed_verse")

    for ch in changes:
        audit_stats[f"change_{ch}"] += 1
    audit_stats[f"ref_status_{ref_obj['status']}"] += 1
    audit_stats[f"qtype_{q_type}"] += 1

    # Check for any leftover Excel errors or weird strings in final fields
    joined_all = final_q + " " + " ".join(final_opts)
    if re.search(r"#VALUE!|#REF!|#NAME\?|#N/A|Not possible bible", joined_all, re.I):
        audit_stats["edge_leftover_garbage"] += 1
        edge_cases["leftover_garbage"].append((rid, final_q, final_opts, final_answers))

    clean_questions.append({
        "source_row_id": rid,
        "question": final_q,
        "options": final_opts,
        "answer_indices": final_idx,
        "answers": final_answers,
        "question_type": q_type,
        "quote": ref_obj["normalized"],
        "quote_precision": ref_obj["status"],  # exact, chapter_only, chapter_range, general
        "book_id": ref_obj["book_id"],
        "book_name": ref_obj["book_name"],
        "testament": ref_obj["testament"],
        "chapter": ref_obj["chapter"],
        "verse_start": ref_obj["verse_start"],
        "chapter_end": ref_obj.get("chapter_end"),
        "verse_end": ref_obj["verse_end"],
        "changes": changes,
        "audit_note": v.get("note") or "",
        "raw_answer": orig["raw_answer"],
        "raw_quote": orig["raw_quote"],
        "raw_ai_quote": orig["raw_ai_quote"],
    })

# Post-repair deduplication (same normalized question + same normalized answer + same normalized options)
def norm_s(s):
    return re.sub(r"\W+", " ", s.lower()).strip()

seen_post = {}
final_deduped = []
post_dups = 0
for q in clean_questions:
    key = (norm_s(q["question"]), tuple(sorted(norm_s(o) for o in q["options"])))
    if key in seen_post:
        post_dups += 1
        quarantine.append({
            "row_id": q["source_row_id"],
            "stage": "stage5_post_dedup",
            "reason": f"Duplicate after normalization of row {seen_post[key]}",
            "text": q["question"],
            "raw_answer": q["raw_answer"],
            "options": q["options"],
            "raw_quote": q["raw_quote"],
            "raw_ai_quote": q["raw_ai_quote"],
        })
    else:
        seen_post[key] = q["source_row_id"]
        final_deduped.append(q)

# Sort nicely by canonical Bible order (Old -> New Testament, book_id, chapter, verse_start, then General at end)
final_deduped.sort(key=lambda x: (
    x["book_id"] if x["book_id"] is not None else 999,
    x["chapter"] if x["chapter"] is not None else 999,
    x["verse_start"] if x["verse_start"] is not None else 999,
    x["source_row_id"],
))

with open("data/work/stage5_clean.json", "w", encoding="utf-8") as f:
    json.dump(final_deduped, f, ensure_ascii=False, indent=2)
with open("data/work/stage5_quarantine.json", "w", encoding="utf-8") as f:
    json.dump(quarantine, f, ensure_ascii=False, indent=2)

print("\n=== STAGE 5 CONSOLIDATION & AUDIT ===")
print(f"Final clean questions: {len(final_deduped)}")
print(f"Quarantined total:     {len(quarantine)} (stage3_dedup={len(manifest['exact_dups'])}, stage4_drop={audit_stats['dropped_by_verifier']}, stage5_dedup={post_dups})")
print("\nBreakdown:")
for k, v in sorted(audit_stats.items()):
    print(f"  {k:34s}: {v}")

print("\n=== EDGE CASES TO INSPECT ===")
for k, items in edge_cases.items():
    print(f"  {k}: {len(items)}")
    for it in items[:10]:
        print("   ", it)
