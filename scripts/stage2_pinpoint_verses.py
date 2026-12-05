"""
Stage 2: Pinpoint exact verses for chapter-only / book-only / missing quotes
and validate every existing quote & ai_quote against the 31,104-verse ESV Bible.
"""
import json
import math
import re
import sqlite3
from collections import Counter, defaultdict

# ---------------------------------------------------------------------------
# 1. Load ESV Bible & build BM25 index
# ---------------------------------------------------------------------------
conn = sqlite3.connect("data/raw/quizeditor_project.db")
cur = conn.cursor()

books = {
    r[0]: {"id": r[0], "short_name": r[1], "long_name": r[2], "color": r[3]}
    for r in cur.execute("SELECT id, short_name, long_name, color FROM book").fetchall()
}

verses = []  # list of (book_id, chapter, verse, text)
verse_map = {}  # (b, c, v) -> idx
chapter_verses = defaultdict(list)  # (b, c) -> list of (v, idx)
book_verses = defaultdict(list)  # b -> list of idx

for b, c, v, txt in cur.execute(
    "SELECT book, chapter, verse, text FROM bible ORDER BY book, chapter, verse"
).fetchall():
    idx = len(verses)
    verses.append((b, c, v, txt))
    verse_map[(b, c, v)] = idx
    chapter_verses[(b, c)].append((v, idx))
    book_verses[b].append(idx)

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "did", "do",
    "does", "doing", "done", "for", "from", "had", "has", "have", "having", "he",
    "her", "here", "hers", "him", "his", "how", "i", "if", "in", "into", "is",
    "it", "its", "me", "my", "no", "not", "of", "on", "or", "our", "out", "she",
    "so", "than", "that", "the", "their", "them", "then", "there", "these", "they",
    "this", "those", "to", "too", "up", "us", "was", "we", "were", "what", "when",
    "where", "which", "who", "whom", "whose", "why", "will", "with", "would", "you",
    "your", "yours", "shall", "should", "unto", "thee", "thou", "thy", "ye", "hath",
    "doth", "said", "say", "saying", "according", "bible", "following", "true", "false",
    "because", "about", "after", "before", "between", "during", "through", "over",
    "under", "again", "also", "all", "any", "both", "each", "more", "most", "other",
    "some", "such", "only", "own", "same", "very", "can", "just", "now", "one", "two",
    "many", "much", "upon", "came", "come", "went", "go", "going", "made", "make",
    "called", "told", "asked", "answered", "spoke", "given", "gave", "give", "take",
    "took", "taken", "brought", "bring", "saw", "see", "seen", "knew", "know", "known",
    "people", "man", "men", "god", "lord", "jesus", "christ",  # kept with low weight via IDF anyway; remove high-freq generic? Wait: keep god/lord/jesus/man out of stopwords!
}
# Actually keep biblical words like god, lord, jesus, man, men, people, one, two in tokens so IDF handles them naturally!
STOPWORDS -= {"god", "lord", "jesus", "christ", "man", "men", "people", "one", "two", "said", "called", "came", "went", "made", "gave", "took", "saw", "knew"}

NUM_WORDS = {
    "zero": "0", "one": "1", "first": "1", "two": "2", "second": "2", "three": "3", "third": "3",
    "four": "4", "fourth": "4", "five": "5", "fifth": "5", "six": "6", "sixth": "6",
    "seven": "7", "seventh": "7", "eight": "8", "eighth": "8", "nine": "9", "ninth": "9",
    "ten": "10", "tenth": "10", "eleven": "11", "twelve": "12", "thirteen": "13",
    "fourteen": "14", "fifteen": "15", "sixteen": "16", "seventeen": "17", "eighteen": "18",
    "nineteen": "19", "twenty": "20", "thirty": "30", "forty": "40", "fifty": "50",
    "sixty": "60", "seventy": "70", "eighty": "80", "ninety": "90", "hundred": "100",
    "thousand": "1000",
}
DIGIT_TO_WORD = {
    "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six",
    "7": "seven", "8": "eight", "9": "nine", "10": "ten", "11": "eleven", "12": "twelve",
    "13": "thirteen", "14": "fourteen", "15": "fifteen", "20": "twenty", "30": "thirty",
    "40": "forty", "50": "fifty", "60": "sixty", "70": "seventy", "80": "eighty",
    "90": "ninety", "100": "hundred", "1000": "thousand",
}

TOKEN_RE = re.compile(r"[a-z0-9']+")

def stem_simple(w: str) -> str:
    w = w.strip("'")
    if w.endswith("'s"):
        w = w[:-2]
    if len(w) > 4:
        if w.endswith("ies"):
            return w[:-3] + "y"
        if w.endswith("ing"):
            return w[:-3]
        if w.endswith("ed"):
            return w[:-2]
        if w.endswith("es") and not w.endswith(("ses", "zes")):
            return w[:-1]
        if w.endswith("s") and not w.endswith("ss"):
            return w[:-1]
    return w

def tokenize(text: str, expand_nums=False):
    raw = TOKEN_RE.findall(text.lower())
    out = []
    for w in raw:
        w = w.strip("'")
        if not w or w in STOPWORDS:
            continue
        st = stem_simple(w)
        if st and st not in STOPWORDS:
            out.append(st)
        if expand_nums:
            if w in NUM_WORDS:
                out.append(NUM_WORDS[w])
            elif w in DIGIT_TO_WORD:
                out.append(DIGIT_TO_WORD[w])
    return out

# Build inverted index & IDF across 31,104 verses
N_DOCS = len(verses)
doc_tokens = []
doc_tf = []
doc_len = []
df = Counter()
inv_index = defaultdict(list)

for idx, (b, c, v, txt) in enumerate(verses):
    toks = tokenize(txt, expand_nums=True)
    doc_tokens.append(toks)
    tf = Counter(toks)
    doc_tf.append(tf)
    doc_len.append(len(toks))
    for t in tf:
        df[t] += 1
        inv_index[t].append(idx)

avg_dl = sum(doc_len) / N_DOCS
idf = {t: math.log((N_DOCS - cnt + 0.5) / (cnt + 0.5) + 1.0) for t, cnt in df.items()}

K1 = 1.5
B = 0.75

def score_doc_bm25(doc_idx: int, q_weights: dict) -> float:
    tf = doc_tf[doc_idx]
    dl = doc_len[doc_idx]
    if dl == 0:
        return 0.0
    s = 0.0
    denom_base = K1 * (1.0 - B + B * dl / avg_dl)
    for t, w in q_weights.items():
        f = tf.get(t, 0)
        if f > 0:
            s += w * idf.get(t, 1.0) * (f * (K1 + 1.0)) / (f + denom_base)
    return s

def build_query_weights(row):
    """Build weighted token dict from question text + matched/raw answer."""
    q_toks = tokenize(row["text"], expand_nums=True)
    ans_text = " ".join(row["matched_answers"]) if row["matched_answers"] else (
        "" if row["ans_status"] == "excel_error" else row["raw_answer"]
    )
    a_toks = tokenize(ans_text, expand_nums=True)

    weights = defaultdict(float)
    for t in q_toks:
        weights[t] = max(weights[t], 1.0)
    for t in a_toks:
        weights[t] = max(weights[t], 1.35)  # Answer terms are extra informative!
    # Boost numbers slightly
    for t in list(weights.keys()):
        if t.isdigit():
            weights[t] *= 1.4
    return dict(weights)

def max_possible_score(q_weights: dict) -> float:
    if not q_weights:
        return 1.0
    # Upper bound if every query term appears once in an average-length verse
    return sum(w * idf.get(t, 1.0) for t, w in q_weights.items())

def format_ref_str(bid, ch1, v1, ch2=None, v2=None):
    bname = books[bid]["long_name"]
    if v1 is None:
        return f"{bname} {ch1}"
    if ch2 is not None and ch2 != ch1:
        return f"{bname} {ch1}:{v1}-{ch2}:{v2}"
    if v2 is not None and v2 > v1:
        return f"{bname} {ch1}:{v1}-{v2}"
    return f"{bname} {ch1}:{v1}"

def get_passage_indices(ref):
    b = ref["book_id"]
    ch1 = ref["chapter"]
    ch2 = ref.get("chapter_end") or ch1
    v1 = ref.get("verse_start")
    v2 = ref.get("verse_end")
    out = []
    if v1 is None:
        for ch in range(ch1, ch2 + 1):
            out.extend(idx for _, idx in chapter_verses.get((b, ch), []))
        return out
    if ch1 == ch2:
        for v in range(v1, (v2 or v1) + 1):
            if (b, ch1, v) in verse_map:
                out.append(verse_map[(b, ch1, v)])
    else:
        for ch in range(ch1, ch2 + 1):
            for v, idx in chapter_verses.get((b, ch), []):
                if ch == ch1 and v < v1:
                    continue
                if ch == ch2 and v2 and v > v2:
                    continue
                out.append(idx)
    return out

def score_passage(indices, q_weights):
    """Score a set of verse indices: best single verse + combined union coverage."""
    if not indices or not q_weights:
        return 0.0, 0.0, []
    best_single = 0.0
    union_tf = Counter()
    for idx in indices:
        sc = score_doc_bm25(idx, q_weights)
        if sc > best_single:
            best_single = sc
        union_tf.update(doc_tf[idx])
    matched_idf = sum(w * idf.get(t, 1.0) for t, w in q_weights.items() if union_tf.get(t, 0) > 0)
    coverage = matched_idf / max(max_possible_score(q_weights), 1e-6)
    return best_single, coverage, [t for t in q_weights if union_tf.get(t, 0) > 0]

def pinpoint_in_indices(indices, q_weights):
    """Find best 1-verse or 2-3 verse window inside a candidate ordered list of verse indices."""
    if not indices or not q_weights:
        return None
    scored = [(score_doc_bm25(idx, q_weights), idx) for idx in indices]
    best_sc, best_idx = max(scored, key=lambda x: x[0])
    pos = indices.index(best_idx)

    # Compute single-verse coverage
    def cov_of(idx_slice):
        u = Counter()
        for ii in idx_slice:
            u.update(doc_tf[ii])
        matched = sum(w * idf.get(t, 1.0) for t, w in q_weights.items() if u.get(t, 0) > 0)
        return matched / max(max_possible_score(q_weights), 1e-6)

    best_slice = [best_idx]
    best_cov = cov_of(best_slice)

    # Check if expanding by +/-1 adjacent verse meaningfully boosts coverage (>= +0.18)
    for start in range(max(0, pos - 1), pos + 1):
        for end in range(pos + 1, min(len(indices), pos + 3)):
            if end - start > 3:
                continue
            sl = indices[start:end]
            # Must be contiguous in same chapter
            b0, c0, v0, _ = verses[sl[0]]
            b1, c1, v1, _ = verses[sl[-1]]
            if b0 != b1 or c0 != c1 or (v1 - v0) != (len(sl) - 1):
                continue
            c_val = cov_of(sl)
            gain_needed = 0.16 * (len(sl) - 1)
            if c_val >= best_cov + gain_needed:
                best_cov = c_val
                best_slice = sl

    b0, c0, v0, _ = verses[best_slice[0]]
    b1, c1, v1, _ = verses[best_slice[-1]]
    return {
        "book_id": b0,
        "book_name": books[b0]["long_name"],
        "chapter": c0,
        "chapter_end": c1,
        "verse_start": v0,
        "verse_end": v1,
        "normalized": format_ref_str(b0, c0, v0, c1, v1),
        "bm25": round(best_sc, 3),
        "coverage": round(best_cov, 3),
    }

def search_bible(q_weights, restrict_book=None, top_k=3):
    """Fast inverted-index BM25 search across whole Bible or one book."""
    if not q_weights:
        return []
    # Use top 12 highest-IDF terms to gather candidates quickly
    sorted_terms = sorted(q_weights.keys(), key=lambda t: q_weights[t] * idf.get(t, 1.0), reverse=True)[:12]
    cand_scores = defaultdict(float)
    for t in sorted_terms:
        w = q_weights[t]
        t_idf = idf.get(t, 1.0)
        for doc_idx in inv_index.get(t, ()):
            if restrict_book is not None and verses[doc_idx][0] != restrict_book:
                continue
            f = doc_tf[doc_idx][t]
            dl = doc_len[doc_idx]
            cand_scores[doc_idx] += w * t_idf * (f * (K1 + 1.0)) / (f + K1 * (1.0 - B + B * dl / avg_dl))
    if not cand_scores:
        return []
    top_docs = sorted(cand_scores.items(), key=lambda x: -x[1])[:top_k]
    out = []
    for doc_idx, sc in top_docs:
        b, c, v, txt = verses[doc_idx]
        # Compute full coverage
        _, cov, _ = score_passage([doc_idx], q_weights)
        out.append({
            "book_id": b,
            "book_name": books[b]["long_name"],
            "chapter": c,
            "chapter_end": c,
            "verse_start": v,
            "verse_end": v,
            "normalized": format_ref_str(b, c, v),
            "bm25": round(sc, 3),
            "coverage": round(cov, 3),
        })
    return out

# ---------------------------------------------------------------------------
# 2. Run Stage 2 across all 10,595 Stage 1 rows
# ---------------------------------------------------------------------------
with open("data/work/stage1_normalized.json", "r", encoding="utf-8") as f:
    rows = json.load(f)

SINGLE_CH_BOOKS = {31, 57, 63, 64, 65}
stats = Counter()
suspect_ai_quotes = []

for row in rows:
    q_weights = build_query_weights(row)
    valid_q = [x for x in row["quote_refs"] if x["status"] in ("exact", "chapter_only", "chapter_range")]
    valid_aq = [x for x in row["ai_quote_refs"] if x["status"] in ("exact", "chapter_only", "chapter_range")]
    valid_t = [x for x in row["text_refs"] if x["status"] in ("exact", "chapter_only", "chapter_range")]

    # Upgrade single-chapter book_only to chapter 1
    if not valid_q and row["quote_refs"] and row["quote_refs"][0]["status"] == "book_only":
        bid = row["quote_refs"][0]["book_id"]
        if bid in SINGLE_CH_BOOKS:
            valid_q = [{
                "status": "chapter_only", "book_id": bid, "book_name": books[bid]["long_name"],
                "chapter": 1, "chapter_end": 1, "verse_start": None, "verse_end": None,
                "normalized": f"{books[bid]['long_name']} 1"
            }]

    resolved = None
    resolution_method = None
    needs_quote_verify = False
    alt_candidates = []

    # CASE A: Exact quote from original `quote` column
    exact_qs = [x for x in valid_q if x["status"] == "exact"]
    exact_aqs = [x for x in valid_aq if x["status"] == "exact"]

    if exact_qs:
        q0 = exact_qs[0]
        # Collect all verse indices across all exact refs in `quote` (handles multi-ref like Gen 2:7-9, 2:15-23, 3:1-19)
        all_idx = []
        for qr in exact_qs:
            all_idx.extend(get_passage_indices(qr))
        q_sc, q_cov, _ = score_passage(all_idx, q_weights)

        # If passage is wide (>4 verses), try to pinpoint exact sub-verse inside it!
        if len(all_idx) > 4:
            pin = pinpoint_in_indices(all_idx, q_weights)
            if pin and pin["coverage"] >= 0.30:
                resolved = pin
                resolution_method = "exact_quote_narrowed"
            else:
                resolved = {**q0, "bm25": round(q_sc, 3), "coverage": round(q_cov, 3)}
                resolution_method = "exact_quote_kept_range"
        else:
            # Check if ai_quote is inside same chapter and higher coverage
            if exact_aqs and exact_aqs[0]["book_id"] == q0["book_id"] and exact_aqs[0]["chapter"] == q0["chapter"]:
                aq0 = exact_aqs[0]
                aq_idx = get_passage_indices(aq0)
                aq_sc, aq_cov, _ = score_passage(aq_idx, q_weights)
                if aq_cov > q_cov + 0.15 and aq_sc > q_sc:
                    resolved = {**aq0, "bm25": round(aq_sc, 3), "coverage": round(aq_cov, 3)}
                    resolution_method = "exact_quote_refined_by_ai"
                else:
                    resolved = {**q0, "bm25": round(q_sc, 3), "coverage": round(q_cov, 3)}
                    resolution_method = "exact_quote_verified"
            else:
                resolved = {**q0, "bm25": round(q_sc, 3), "coverage": round(q_cov, 3)}
                resolution_method = "exact_quote_verified"

    # CASE B: Chapter-only (from quote, ai_quote, or question text)
    elif any(x["status"] in ("chapter_only", "chapter_range") for x in (valid_q or valid_t or valid_aq)):
        src_list = valid_q if valid_q else (valid_t if valid_t else valid_aq)
        src_label = "quote" if valid_q else ("text" if valid_t else "ai_quote")
        ch_ref = src_list[0]
        indices = get_passage_indices(ch_ref)
        pin = pinpoint_in_indices(indices, q_weights)
        if pin and pin["bm25"] >= 4.0 and pin["coverage"] >= 0.25:
            resolved = pin
            resolution_method = f"pinpointed_from_{src_label}_high"
        elif pin and pin["bm25"] >= 2.0 and pin["coverage"] >= 0.14:
            resolved = pin
            resolution_method = f"pinpointed_from_{src_label}_med"
        else:
            # Keep chapter-level reference, flag if very low overlap
            resolved = {
                "book_id": ch_ref["book_id"],
                "book_name": ch_ref["book_name"],
                "chapter": ch_ref["chapter"],
                "chapter_end": ch_ref.get("chapter_end") or ch_ref["chapter"],
                "verse_start": None,
                "verse_end": None,
                "normalized": ch_ref["normalized"],
                "bm25": pin["bm25"] if pin else 0.0,
                "coverage": pin["coverage"] if pin else 0.0,
            }
            resolution_method = f"chapter_kept_{src_label}_low_overlap"
            if (pin["coverage"] if pin else 0.0) < 0.12:
                needs_quote_verify = True

    # CASE C: Exact quote ONLY from `ai_quote` (2,567 rows!) — verify against ESV!
    elif exact_aqs:
        aq0 = exact_aqs[0]
        aq_idx = get_passage_indices(aq0)
        aq_sc, aq_cov, _ = score_passage(aq_idx, q_weights)

        # Also check +/- 2 verses around aq0 in same chapter (Copilot is often off by 1 verse!)
        b, ch = aq0["book_id"], aq0["chapter"]
        v1 = aq0["verse_start"]
        v2 = aq0.get("verse_end") or v1
        nearby_idx = [
            verse_map[(b, ch, vv)]
            for vv in range(max(1, v1 - 2), v2 + 3)
            if (b, ch, vv) in verse_map
        ]
        pin_near = pinpoint_in_indices(nearby_idx, q_weights)

        if aq_cov >= 0.22 and aq_sc >= 3.0:
            resolved = {**aq0, "bm25": round(aq_sc, 3), "coverage": round(aq_cov, 3)}
            resolution_method = "ai_quote_verified_high"
        elif pin_near and pin_near["coverage"] >= aq_cov + 0.18 and pin_near["bm25"] >= 4.0:
            resolved = pin_near
            resolution_method = "ai_quote_adjusted_nearby"
        elif aq_cov >= 0.12 and aq_sc >= 1.5:
            resolved = {**aq0, "bm25": round(aq_sc, 3), "coverage": round(aq_cov, 3)}
            resolution_method = "ai_quote_verified_med"
        else:
            # Low overlap — search whole Bible to see if ai_quote was hallucinated!
            alt_candidates = search_bible(q_weights, top_k=3)
            resolved = {**aq0, "bm25": round(aq_sc, 3), "coverage": round(aq_cov, 3)}
            resolution_method = "ai_quote_suspect_low_overlap"
            needs_quote_verify = True
            suspect_ai_quotes.append(row["row_id"])

    # CASE D: Exact from question text
    elif valid_t and valid_t[0]["status"] == "exact":
        t0 = valid_t[0]
        t_idx = get_passage_indices(t0)
        t_sc, t_cov, _ = score_passage(t_idx, q_weights)
        resolved = {**t0, "bm25": round(t_sc, 3), "coverage": round(t_cov, 3)}
        resolution_method = "exact_from_question_text"

    # CASE E: Book-only (multi-chapter book like Genesis, Luke, 1 Peter)
    elif (row["quote_refs"] and row["quote_refs"][0]["status"] == "book_only") or (
        row["ai_quote_refs"] and row["ai_quote_refs"][0]["status"] == "book_only"
    ):
        bref = row["quote_refs"][0] if (row["quote_refs"] and row["quote_refs"][0]["status"] == "book_only") else row["ai_quote_refs"][0]
        cands = search_bible(q_weights, restrict_book=bref["book_id"], top_k=3)
        alt_candidates = cands
        if cands and cands[0]["bm25"] >= 8.0 and cands[0]["coverage"] >= 0.35:
            resolved = cands[0]
            resolution_method = "book_only_matched_high"
        else:
            resolved = {
                "book_id": bref["book_id"],
                "book_name": bref["book_name"],
                "chapter": None,
                "chapter_end": None,
                "verse_start": None,
                "verse_end": None,
                "normalized": bref["book_name"],
                "bm25": cands[0]["bm25"] if cands else 0.0,
                "coverage": cands[0]["coverage"] if cands else 0.0,
            }
            resolution_method = "book_only_needs_verify"
            needs_quote_verify = True

    # CASE F: Missing / Unparseable / Meta Bible
    else:
        cands = search_bible(q_weights, top_k=3)
        alt_candidates = cands
        if cands and cands[0]["bm25"] >= 14.0 and cands[0]["coverage"] >= 0.45:
            resolved = cands[0]
            resolution_method = "missing_recovered_high"
        else:
            resolved = None
            resolution_method = "missing_or_meta_needs_verify"
            needs_quote_verify = True

    row["resolved_ref"] = resolved
    row["resolution_method"] = resolution_method
    row["needs_quote_verify"] = needs_quote_verify
    row["alt_candidates"] = alt_candidates
    stats[resolution_method] += 1

with open("data/work/stage2_verses.json", "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=2)

print("=== STAGE 2 SUMMARY ===")
for k, v in stats.most_common():
    print(f"  {k:36s}: {v}")
print(f"\nTotal flagged needs_quote_verify: {sum(1 for r in rows if r['needs_quote_verify'])}")
print(f"Total with exact verse(s) now: {sum(1 for r in rows if r['resolved_ref'] and r['resolved_ref'].get('verse_start') is not None)}")
print(f"Total with chapter-level ref: {sum(1 for r in rows if r['resolved_ref'] and r['resolved_ref'].get('chapter') is not None and r['resolved_ref'].get('verse_start') is None)}")

# Print 15 sample pinpointed verses from chapter_only so we can eyeball accuracy!
print("\n=== SAMPLE PINPOINTED VERSES (from chapter_only) ===")
shown = 0
for r in rows:
    if r["resolution_method"] == "pinpointed_from_quote_high" and shown < 15:
        ref = r["resolved_ref"]
        vtxt = " ".join(
            verses[verse_map[(ref["book_id"], ref["chapter"], vv)]][3]
            for vv in range(ref["verse_start"], ref["verse_end"] + 1)
            if (ref["book_id"], ref["chapter"], vv) in verse_map
        )
        print(f"  Row {r['row_id']}: raw={r['raw_quote'].strip()!r} -> {ref['normalized']} (cov={ref['coverage']})")
        print(f"    Q: {r['text'][:90]} | A: {r['matched_answers']}")
        print(f"    ESV: {vtxt[:140]}")
        shown += 1

# Print 10 suspect ai_quotes with top Bible search candidate!
print("\n=== SAMPLE SUSPECT AI_QUOTES ===")
for rid in suspect_ai_quotes[:10]:
    r = rows[rid]
    top_alt = r["alt_candidates"][0]["normalized"] if r["alt_candidates"] else "None"
    print(f"  Row {rid}: ai_quote={r['raw_ai_quote']!r} (cov={r['resolved_ref']['coverage']}) | BibleSearch={top_alt} | Q={r['text'][:75]} | A={r['matched_answers']}")
