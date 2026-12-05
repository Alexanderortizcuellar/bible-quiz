"""
Stage 3: Deduplicate exact duplicate rows, analyze anomalies across all rows,
and organize all remaining unique questions into chapter-grouped verification
batches (~50 questions each) with attached ESV Bible scripture context.
"""
import json
import os
import re
import sqlite3
from collections import Counter, defaultdict

os.makedirs("data/work/batches", exist_ok=True)
os.makedirs("data/work/verified", exist_ok=True)

conn = sqlite3.connect("data/raw/quizeditor_project.db")
cur = conn.cursor()

books = {
    r[0]: {"id": r[0], "short_name": r[1], "long_name": r[2]}
    for r in cur.execute("SELECT id, short_name, long_name FROM book").fetchall()
}

# Load full Bible indexed by (book_id, chapter) -> list of (verse, text)
chapter_texts = defaultdict(list)
verse_text = {}
for b, c, v, txt in cur.execute(
    "SELECT book, chapter, verse, text FROM bible ORDER BY book, chapter, verse"
).fetchall():
    chapter_texts[(b, c)].append((v, txt))
    verse_text[(b, c, v)] = txt

rows = json.load(open("data/work/stage2_verses.json", encoding="utf-8"))

# ---------------------------------------------------------------------------
# 1. Exact deduplication (same normalized question text + same sorted option set)
# ---------------------------------------------------------------------------
def norm_key(s):
    return re.sub(r"\W+", " ", s.lower()).strip()

seen_exact = {}
unique_rows = []
exact_dups = []

for r in rows:
    qkey = norm_key(r["text"])
    okey = tuple(sorted(norm_key(o) for o in r["options"]))
    full_key = (qkey, okey)
    if full_key in seen_exact:
        # Keep whichever has exact_match or better quote
        prev = seen_exact[full_key]
        prev_score = (1 if prev["ans_status"] == "exact_match" else 0) + (
            1 if prev["resolved_ref"] and prev["resolved_ref"].get("verse_start") else 0
        )
        curr_score = (1 if r["ans_status"] == "exact_match" else 0) + (
            1 if r["resolved_ref"] and r["resolved_ref"].get("verse_start") else 0
        )
        if curr_score > prev_score:
            exact_dups.append({"dropped_row_id": prev["row_id"], "kept_row_id": r["row_id"], "text": prev["text"]})
            seen_exact[full_key] = r
        else:
            exact_dups.append({"dropped_row_id": r["row_id"], "kept_row_id": prev["row_id"], "text": r["text"]})
    else:
        seen_exact[full_key] = r

# Preserve original row order
kept_ids = {r["row_id"] for r in seen_exact.values()}
unique_rows = [r for r in rows if r["row_id"] in kept_ids]

print(f"Total rows: {len(rows)}")
print(f"Exact duplicates removed: {len(exact_dups)}")
print(f"Unique rows to verify: {len(unique_rows)}")

# ---------------------------------------------------------------------------
# 2. Group into verification batches (~45-50 questions each)
#    Strategy:
#    - Cluster questions that share the same (book_id, chapter) together when
#      there are >= 3 questions in that chapter (so ESV chapter text is included once!).
#    - Group remaining standalone/scattered questions by book order (~45 per batch),
#      attaching only their relevant ESV verses (+/- 2 verses) + alt candidates.
# ---------------------------------------------------------------------------
by_chapter = defaultdict(list)
no_chapter = []

for r in unique_rows:
    ref = r["resolved_ref"]
    if ref and ref.get("book_id") and ref.get("chapter"):
        by_chapter[(ref["book_id"], ref["chapter"])].append(r)
    else:
        no_chapter.append(r)

clustered_chapters = {}
scattered = []
for key, grp in sorted(by_chapter.items()):
    if len(grp) >= 4:
        clustered_chapters[key] = grp
    else:
        scattered.extend(grp)

print(f"Chapter-clustered groups (>=4 Qs/ch): {len(clustered_chapters)} chapters, {sum(len(g) for g in clustered_chapters.values())} questions")
print(f"Scattered (<4 Qs/ch): {len(scattered)} questions")
print(f"No chapter resolved: {len(no_chapter)} questions")

def get_verse_snippet(b, c, v1, v2, pad=2):
    v_start = max(1, (v1 or 1) - pad)
    v_end = (v2 or v1 or 1) + pad
    lines = []
    for v in range(v_start, v_end + 1):
        if (b, c, v) in verse_text:
            lines.append(f"{v}: {verse_text[(b, c, v)]}")
    if not lines:
        return ""
    return f"[{books[b]['long_name']} {c}:{v_start}-{min(v_end, chapter_texts[(b,c)][-1][0])}] " + " ".join(lines)

def get_chapter_text_block(b, c, max_chars=7000):
    ch_vs = chapter_texts.get((b, c), [])
    parts = [f"{v}:{txt}" for v, txt in ch_vs]
    full = " ".join(parts)
    if len(full) <= max_chars:
        return f"=== {books[b]['long_name']} {c} (ESV) ===\n{full}"
    return None  # Very long chapter (e.g. Psalm 119); fall back to per-question snippets!

def pack_question(r, include_snippet=True):
    ref = r["resolved_ref"]
    ref_str = ref["normalized"] if ref else None
    cur_ans = (
        r["matched_answers"]
        if r["matched_answers"]
        else ([r["raw_answer"]] if r["raw_answer"] else [])
    )
    # Show current marked indices if matched
    cur_idx = [r["options"].index(a) for a in r["matched_answers"] if a in r["options"]]
    item = {
        "id": r["row_id"],
        "q": r["text"],
        "opts": r["options"],
        "cur_ans": cur_ans if not cur_idx else None,
        "cur_idx": cur_idx,
        "ans_st": r["ans_status"],
        "ref": ref_str,
        "raw_q_ref": r["raw_quote"].strip() if r["raw_quote"].strip() else None,
        "raw_ai_ref": r["raw_ai_quote"].strip() if r["raw_ai_quote"].strip() else None,
        "q_verify": r["needs_quote_verify"],
    }
    if include_snippet:
        snips = []
        if ref and ref.get("book_id") and ref.get("chapter"):
            if ref.get("verse_start"):
                snips.append(get_verse_snippet(ref["book_id"], ref["chapter"], ref["verse_start"], ref.get("verse_end") or ref["verse_start"], pad=2))
            else:
                # Chapter only: grab first 12 verses or best snippet
                ch_vs = chapter_texts.get((ref["book_id"], ref["chapter"]), [])
                snips.append(f"[{books[ref['book_id']]['long_name']} {ref['chapter']}] " + " ".join(f"{v}:{t}" for v, t in ch_vs[:15]))
        # Add top-2 alt Bible search candidates if quote is suspect/missing
        if r["needs_quote_verify"] and r.get("alt_candidates"):
            for cand in r["alt_candidates"][:2]:
                snips.append("CANDIDATE " + get_verse_snippet(cand["book_id"], cand["chapter"], cand["verse_start"], cand["verse_end"], pad=1))
        if snips:
            item["esv"] = " | ".join(s for s in snips if s)
    return item

batches = []
BATCH_TARGET = 45

# Pack chapter-clustered questions into batches, keeping chapters intact where possible
curr_batch_qs = []
curr_batch_chapters = {}  # "Book Ch" -> text

def flush_chapter_batch():
    global curr_batch_qs, curr_batch_chapters
    if curr_batch_qs:
        batches.append({
            "kind": "chapter_clustered",
            "chapters": curr_batch_chapters,
            "questions": curr_batch_qs,
        })
        curr_batch_qs = []
        curr_batch_chapters = {}

for (b, c), grp in clustered_chapters.items():
    ch_block = get_chapter_text_block(b, c)
    ch_key = f"{books[b]['long_name']} {c}"
    if ch_block is None:
        # Very long chapter -> put in scattered so each Q gets tight +/-2 verse window
        scattered.extend(grp)
        continue
    # If adding this chapter exceeds batch target (and we already have >= 20 Qs), flush first
    if curr_batch_qs and (len(curr_batch_qs) + len(grp) > 55 or len(curr_batch_chapters) >= 4):
        flush_chapter_batch()
    # If single chapter itself has > 55 questions, split across two batches sharing that chapter text
    if len(grp) > 55:
        for i in range(0, len(grp), 45):
            sub = grp[i:i+45]
            batches.append({
                "kind": "chapter_clustered",
                "chapters": {ch_key: ch_block},
                "questions": [pack_question(r, include_snippet=r["needs_quote_verify"]) for r in sub],
            })
    else:
        curr_batch_chapters[ch_key] = ch_block
        for r in grp:
            curr_batch_qs.append(pack_question(r, include_snippet=r["needs_quote_verify"]))
        if len(curr_batch_qs) >= BATCH_TARGET:
            flush_chapter_batch()

flush_chapter_batch()

# Pack scattered + no_chapter questions into batches of 45
all_scattered = scattered + no_chapter
for i in range(0, len(all_scattered), BATCH_TARGET):
    sub = all_scattered[i:i+BATCH_TARGET]
    batches.append({
        "kind": "snippet_per_question",
        "chapters": {},
        "questions": [pack_question(r, include_snippet=True) for r in sub],
    })

# Clean old batch files if any and save
for fname in os.listdir("data/work/batches"):
    if fname.endswith(".json"):
        os.remove(os.path.join("data/work/batches", fname))

manifest = []
for b_idx, batch in enumerate(batches):
    batch["batch_id"] = b_idx
    path = f"data/work/batches/batch_{b_idx:04d}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(batch, f, ensure_ascii=False)
    manifest.append({
        "batch_id": b_idx,
        "kind": batch["kind"],
        "num_questions": len(batch["questions"]),
        "chapters": list(batch["chapters"].keys()),
        "file": path,
    })

with open("data/work/batch_manifest.json", "w", encoding="utf-8") as f:
    json.dump({"exact_dups": exact_dups, "total_unique": len(unique_rows), "batches": manifest}, f, ensure_ascii=False, indent=2)

print(f"\nCreated {len(batches)} verification batches in data/work/batches/")
print(f"  Chapter-clustered batches: {sum(1 for b in batches if b['kind'] == 'chapter_clustered')}")
print(f"  Snippet batches:           {sum(1 for b in batches if b['kind'] == 'snippet_per_question')}")
print(f"  Avg questions per batch:   {len(unique_rows)/len(batches):.1f}")
print(f"  Total unique verified:     {sum(len(b['questions']) for b in batches)}")
