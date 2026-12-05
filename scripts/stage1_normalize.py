"""
Stage 1: Normalize raw CSV text, parse & clean quote/ai_quote fields against
the 66-book ESV Bible in data/raw/quizeditor_project.db, and produce
data/work/stage1_normalized.json with detailed diagnostics.
"""
import csv
import json
import os
import re
import sqlite3
from collections import Counter, defaultdict

os.makedirs("data/work", exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Load Bible metadata & exact chapter/verse bounds
# ---------------------------------------------------------------------------
conn = sqlite3.connect("data/raw/quizeditor_project.db")
cur = conn.cursor()

books = {}  # id -> dict
for bid, short_n, long_n, color in cur.execute(
    "SELECT id, short_name, long_name, color FROM book ORDER BY id"
).fetchall():
    books[bid] = {"id": bid, "short_name": short_n, "long_name": long_n, "color": color}

bible_bounds = defaultdict(dict)  # book_id -> {chapter: max_verse}
for b, c, v in cur.execute(
    "SELECT book, chapter, MAX(verse) FROM bible GROUP BY book, chapter"
).fetchall():
    bible_bounds[b][c] = v

SINGLE_CHAPTER_BOOKS = {31, 57, 63, 64, 65}  # Obadiah, Philemon, 2 John, 3 John, Jude

ALIASES = {
    "gen": 1, "ge": 1, "gn": 1, "genesis": 1, "geneses": 1,
    "exod": 2, "exo": 2, "ex": 2, "exodus": 2,
    "lev": 3, "le": 3, "lv": 3, "levi": 3, "leviticus": 3,
    "num": 4, "nu": 4, "nm": 4, "nb": 4, "numbers": 4, "number": 4,
    "deut": 5, "deu": 5, "dt": 5, "deuteronomy": 5, "dueteronomy": 5,
    "josh": 6, "jos": 6, "jsh": 6, "joshua": 6,
    "judg": 7, "jdg": 7, "jg": 7, "jdgs": 7, "judges": 7, "judge": 7,
    "ruth": 8, "rth": 8, "ru": 8,
    "1 sam": 9, "1sam": 9, "1 sa": 9, "1sa": 9, "1 samuel": 9, "i samuel": 9, "i sam": 9, "1st samuel": 9, "first samuel": 9,
    "2 sam": 10, "2sam": 10, "2 sa": 10, "2sa": 10, "2 samuel": 10, "ii samuel": 10, "ii sam": 10, "2nd samuel": 10, "second samuel": 10,
    "1 kings": 11, "1kings": 11, "1 kgs": 11, "1kgs": 11, "1 ki": 11, "1ki": 11, "i kings": 11, "1st kings": 11, "1 king": 11, "1st king": 11, "first kings": 11,
    "2 kings": 12, "2kings": 12, "2 kgs": 12, "2kgs": 12, "2 ki": 12, "2ki": 12, "ii kings": 12, "2nd kings": 12, "2 king": 12, "2nd king": 12, "second kings": 12,
    "1 chron": 13, "1chron": 13, "1 chr": 13, "1chr": 13, "1 ch": 13, "1ch": 13, "1 chronicles": 13, "1 chronicle": 13, "i chronicles": 13, "1st chronicles": 13, "first chronicles": 13,
    "2 chron": 14, "2chron": 14, "2 chr": 14, "2chr": 14, "2 ch": 14, "2ch": 14, "2 chronicles": 14, "2 chronicle": 14, "ii chronicles": 14, "2nd chronicles": 14, "second chronicles": 14,
    "ezra": 15, "ezr": 15,
    "neh": 16, "ne": 16, "nehemiah": 16,
    "esth": 17, "est": 17, "es": 17, "esther": 17,
    "job": 18, "jb": 18,
    "ps": 19, "psa": 19, "psalm": 19, "psalms": 19, "pss": 19, "psm": 19,
    "prov": 20, "pro": 20, "pr": 20, "prv": 20, "proverbs": 20, "proverb": 20,
    "eccl": 21, "ecc": 21, "ec": 21, "eccles": 21, "ecclesiastes": 21, "qoh": 21,
    "song": 22, "song of solomon": 22, "song of songs": 22, "sos": 22, "ss": 22, "sng": 22, "cant": 22, "songs": 22, "songs of solomon": 22, "canticles": 22,
    "isa": 23, "is": 23, "isaiah": 23,
    "jer": 24, "je": 24, "jr": 24, "jeremiah": 24,
    "lam": 25, "la": 25, "lamentations": 25, "lamentation": 25,
    "ezek": 26, "eze": 26, "ezk": 26, "ezekiel": 26,
    "dan": 27, "da": 27, "dn": 27, "daniel": 27,
    "hos": 28, "ho": 28, "hosea": 28,
    "joel": 29, "jl": 29, "joe": 29,
    "amos": 30, "am": 30, "amo": 30,
    "obad": 31, "ob": 31, "oba": 31, "obadiah": 31,
    "jonah": 32, "jon": 32, "jnh": 32,
    "mic": 33, "mi": 33, "micah": 33,
    "nah": 34, "na": 34, "nahum": 34,
    "hab": 35, "hb": 35, "habakkuk": 35, "habakuk": 35,
    "zeph": 36, "zep": 36, "zp": 36, "zephaniah": 36,
    "hag": 37, "hg": 37, "haggai": 37,
    "zech": 38, "zec": 38, "zc": 38, "zechariah": 38,
    "mal": 39, "ml": 39, "malachi": 39,
    "matt": 40, "mat": 40, "mt": 40, "matthew": 40, "mathew": 40,
    "mark": 41, "mrk": 41, "mk": 41, "mr": 41,
    "luke": 42, "luk": 42, "lk": 42,
    "john": 43, "joh": 43, "jn": 43, "jhn": 43,
    "acts": 44, "act": 44, "ac": 44, "acts of the apostles": 44,
    "rom": 45, "ro": 45, "rm": 45, "romans": 45, "roman": 45,
    "1 cor": 46, "1cor": 46, "1 co": 46, "1co": 46, "1 corinthians": 46, "1 corinthian": 46, "i corinthians": 46, "1st corinthians": 46, "first corinthians": 46,
    "2 cor": 47, "2cor": 47, "2 co": 47, "2co": 47, "2 corinthians": 47, "2 corinthian": 47, "ii corinthians": 47, "2nd corinthians": 47, "second corinthians": 47,
    "gal": 48, "ga": 48, "galatians": 48, "galatian": 48,
    "eph": 49, "ephes": 49, "ephesians": 49, "ephesian": 49,
    "phil": 50, "php": 50, "pp": 50, "philippians": 50, "philippian": 50,
    "col": 51, "co": 51, "colossians": 51, "colossian": 51,
    "1 thess": 52, "1thess": 52, "1 th": 52, "1th": 52, "1 thes": 52, "1thes": 52, "1 thessalonians": 52, "1st thessalonians": 52, "i thessalonians": 52, "first thessalonians": 52,
    "2 thess": 53, "2thess": 53, "2 th": 53, "2th": 53, "2 thes": 53, "2thes": 53, "2 thessalonians": 53, "2nd thessalonians": 53, "ii thessalonians": 53, "second thessalonians": 53,
    "1 tim": 54, "1tim": 54, "1 ti": 54, "1ti": 54, "1 timothy": 54, "1st timothy": 54, "i timothy": 54, "first timothy": 54,
    "2 tim": 55, "2tim": 55, "2 ti": 55, "2ti": 55, "2 timothy": 55, "2nd timothy": 55, "ii timothy": 55, "second timothy": 55,
    "titus": 56, "tit": 56, "ti": 56,
    "philem": 57, "phm": 57, "pm": 57, "philemon": 57, "phlm": 57,
    "heb": 58, "hebrews": 58, "hebrew": 58,
    "jas": 59, "jam": 59, "jm": 59, "james": 59,
    "1 pet": 60, "1pet": 60, "1 pe": 60, "1pe": 60, "1 pt": 60, "1pt": 60, "1 peter": 60, "1st peter": 60, "i peter": 60, "first peter": 60, "first epistle of peter": 60,
    "2 pet": 61, "2pet": 61, "2 pe": 61, "2pe": 61, "2 pt": 61, "2pt": 61, "2 peter": 61, "2nd peter": 61, "ii peter": 61, "second peter": 61, "second epistle of peter": 61,
    "1 john": 62, "1john": 62, "1 jn": 62, "1jn": 62, "1 joh": 62, "1joh": 62, "1st john": 62, "i john": 62, "first john": 62, "1st epistle of john": 62, "first epistle of john": 62,
    "2 john": 63, "2john": 63, "2 jn": 63, "2jn": 63, "2 joh": 63, "2joh": 63, "2nd john": 63, "ii john": 63, "second john": 63, "2nd epistle of john": 63, "second epistle of john": 63,
    "3 john": 64, "3john": 64, "3 jn": 64, "3jn": 64, "3 joh": 64, "3joh": 64, "3rd john": 64, "iii john": 64, "third john": 64, "3rd epistle of john": 64, "third epistle of john": 64,
    "jude": 65, "jud": 65, "jd": 65,
    "rev": 66, "re": 66, "rv": 66, "revelation": 66, "revelations": 66,
}

# Build sorted regex of book names (longest first) for extracting references embedded in prose
SORTED_BOOK_NAMES = sorted(ALIASES.keys(), key=len, reverse=True)
BOOK_PATTERN = "|".join(re.escape(k) for k in SORTED_BOOK_NAMES)

# Matches embedded Bible ref like "1 Samuel 5:2", "Genesis 2:7-9", "Joshua 9", "2 Kings 5: 1-14", "Revelation 2-3"
EMBEDDED_REF_RE = re.compile(
    rf"\b({BOOK_PATTERN})\.?\s+(\d+)(?:\s*:\s*(\d+)(?:\s*[-–—]\s*(?:(\d+)\s*:\s*)?(\d+))?)?(?:\s*[-–—]\s*(\d+))?\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# 2. Text normalization helpers
# ---------------------------------------------------------------------------
def clean_text(s: str) -> str:
    if not s:
        return ""
    # Replace NBSP and weird spaces with regular space
    s = s.replace("\xa0", " ").replace("\u200b", "").replace("\ufeff", "")
    # Normalize curly quotes & dashes
    s = s.replace("\u2018", "'").replace("\u2019", "'")
    s = s.replace("\u201c", '"').replace("\u201d", '"')
    s = s.replace("\u2013", "-").replace("\u2014", "-")
    s = s.replace("\u2026", "...")
    # Collapse spaces (note: do NOT run this before splitting multi-select answers on double-space!)
    s = re.sub(r"[ \t]+", " ", s).strip()
    return s

def clean_preserve_double_space(s: str) -> str:
    if not s:
        return ""
    s = s.replace("\xa0", " ").replace("\u200b", "").replace("\ufeff", "")
    s = s.replace("\u2018", "'").replace("\u2019", "'")
    s = s.replace("\u201c", '"').replace("\u201d", '"')
    s = s.replace("\u2013", "-").replace("\u2014", "-")
    s = s.replace("\u2026", "...")
    return s.strip()

def format_ref(bid: int, ch1: int, v1=None, ch2=None, v2=None, ch_end=None) -> str:
    bname = books[bid]["long_name"]
    if v1 is None:
        if ch_end and ch_end > ch1:
            return f"{bname} {ch1}-{ch_end}"
        return f"{bname} {ch1}"
    if ch2 is not None and v2 is not None:
        return f"{bname} {ch1}:{v1}-{ch2}:{v2}"
    if v2 is not None and v2 > v1:
        return f"{bname} {ch1}:{v1}-{v2}"
    return f"{bname} {ch1}:{v1}"

def parse_all_refs(raw: str):
    """
    Extract and validate all Bible references found in a raw quote string.
    Returns list of dicts:
      {status, book_id, book_name, chapter, verse_start, chapter_end, verse_end, normalized, raw}
    """
    s = clean_text(raw)
    if not s:
        return []

    # Strip known noise suffixes/prefixes before scanning
    s_clean = re.sub(r"Answer all questions before submitting the quiz.*", "", s, flags=re.I)
    s_clean = re.sub(r"See more of such quizzes.*", "", s_clean, flags=re.I)
    s_clean = re.sub(r"\bthe book of\b", "", s_clean, flags=re.I)
    s_clean = re.sub(r"\bthe (?:1st|2nd|3rd|first|second|third) epistle of\b", "", s_clean, flags=re.I)
    s_clean = re.sub(r"\s+", " ", s_clean).strip()

    # Check if negative AI statement ("There is no Bible verse...", "The Bible does not...", "None")
    if re.search(r"^(none|n/a|not possible|there is no bible verse|the bible does not)", s_clean, re.I):
        return [{"status": "none_or_meta", "raw": s}]

    results = []
    for m in EMBEDDED_REF_RE.finditer(s_clean):
        book_key = re.sub(r"\s+", " ", m.group(1).lower().strip())
        if book_key not in ALIASES:
            continue
        bid = ALIASES[book_key]
        # Avoid false positives like "the first ... 1" or "is 1" or "am 2" inside prose sentences
        if book_key in ("is", "am", "in", "or", "an", "as", "pr", "ex", "es", "ti", "co", "re", "so", "no", "ru", "ho", "na", "ob", "mt", "mk", "lk", "jn", "ac", "ro", "ga", "pp", "he", "jm", "jd"):
            # Only accept 2-letter abbreviations if the whole string is short (not a prose explanation)
            if len(s_clean) > 25:
                continue

        ch1 = int(m.group(2))
        v1 = int(m.group(3)) if m.group(3) else None
        ch2 = int(m.group(4)) if m.group(4) else None
        v2 = int(m.group(5)) if m.group(5) else None
        ch_end = int(m.group(6)) if m.group(6) else None

        # Handle single-chapter books (e.g., "Philemon 1" means chapter 1, NOT verse 1, when it's a chapter quiz;
        # "Jude 1:5" has explicit chapter:verse; "Obadiah 1" is chapter 1)
        if v1 is None:
            if ch1 in bible_bounds[bid]:
                if ch_end and ch_end in bible_bounds[bid] and ch_end > ch1:
                    results.append({
                        "status": "chapter_range",
                        "book_id": bid,
                        "book_name": books[bid]["long_name"],
                        "chapter": ch1,
                        "chapter_end": ch_end,
                        "verse_start": None,
                        "verse_end": None,
                        "normalized": format_ref(bid, ch1, ch_end=ch_end),
                        "raw": m.group(0),
                    })
                else:
                    results.append({
                        "status": "chapter_only",
                        "book_id": bid,
                        "book_name": books[bid]["long_name"],
                        "chapter": ch1,
                        "chapter_end": ch1,
                        "verse_start": None,
                        "verse_end": None,
                        "normalized": format_ref(bid, ch1),
                        "raw": m.group(0),
                    })
            elif bid in SINGLE_CHAPTER_BOOKS and 1 <= ch1 <= bible_bounds[bid][1]:
                ve = ch_end if (ch_end and ch_end <= bible_bounds[bid][1] and ch_end >= ch1) else ch1
                results.append({
                    "status": "exact",
                    "book_id": bid,
                    "book_name": books[bid]["long_name"],
                    "chapter": 1,
                    "chapter_end": 1,
                    "verse_start": ch1,
                    "verse_end": ve,
                    "normalized": format_ref(bid, 1, ch1, v2=ve if ve > ch1 else None),
                    "raw": m.group(0),
                })
            else:
                results.append({
                    "status": "invalid_bounds",
                    "book_id": bid,
                    "book_name": books[bid]["long_name"],
                    "chapter": ch1,
                    "verse_start": None,
                    "verse_end": None,
                    "raw": m.group(0),
                })
        else:
            # Explicit chapter:verse
            if ch1 not in bible_bounds[bid]:
                results.append({"status": "invalid_bounds", "book_id": bid, "book_name": books[bid]["long_name"], "chapter": ch1, "verse_start": v1, "raw": m.group(0)})
                continue
            max_v1 = bible_bounds[bid][ch1]
            if v1 < 1 or v1 > max_v1:
                results.append({"status": "invalid_bounds", "book_id": bid, "book_name": books[bid]["long_name"], "chapter": ch1, "verse_start": v1, "raw": m.group(0)})
                continue
            if ch2 is not None:
                if ch2 not in bible_bounds[bid] or v2 is None or v2 < 1 or v2 > bible_bounds[bid][ch2]:
                    results.append({"status": "invalid_bounds", "book_id": bid, "book_name": books[bid]["long_name"], "chapter": ch1, "verse_start": v1, "chapter_end": ch2, "verse_end": v2, "raw": m.group(0)})
                    continue
                results.append({
                    "status": "exact",
                    "book_id": bid,
                    "book_name": books[bid]["long_name"],
                    "chapter": ch1,
                    "chapter_end": ch2,
                    "verse_start": v1,
                    "verse_end": v2,
                    "normalized": format_ref(bid, ch1, v1, ch2, v2),
                    "raw": m.group(0),
                })
            elif v2 is not None:
                if v2 < v1 or v2 > max_v1:
                    results.append({"status": "invalid_bounds", "book_id": bid, "book_name": books[bid]["long_name"], "chapter": ch1, "verse_start": v1, "verse_end": v2, "raw": m.group(0)})
                    continue
                results.append({
                    "status": "exact",
                    "book_id": bid,
                    "book_name": books[bid]["long_name"],
                    "chapter": ch1,
                    "chapter_end": ch1,
                    "verse_start": v1,
                    "verse_end": v2,
                    "normalized": format_ref(bid, ch1, v1, v2=v2),
                    "raw": m.group(0),
                })
            else:
                results.append({
                    "status": "exact",
                    "book_id": bid,
                    "book_name": books[bid]["long_name"],
                    "chapter": ch1,
                    "chapter_end": ch1,
                    "verse_start": v1,
                    "verse_end": v1,
                    "normalized": format_ref(bid, ch1, v1),
                    "raw": m.group(0),
                })

    if not results:
        # Check book-only
        for bk in SORTED_BOOK_NAMES:
            if len(bk) >= 3 and re.search(rf"\b{re.escape(bk)}\b", s_clean, re.I):
                bid = ALIASES[bk]
                return [{
                    "status": "book_only",
                    "book_id": bid,
                    "book_name": books[bid]["long_name"],
                    "chapter": None,
                    "verse_start": None,
                    "verse_end": None,
                    "normalized": books[bid]["long_name"],
                    "raw": s,
                }]
        return [{"status": "unparseable", "raw": s}]
    return results

# ---------------------------------------------------------------------------
# 3. Process all 10,595 CSV rows
# ---------------------------------------------------------------------------
with open("data/raw/all-questions.csv", "r", encoding="utf-8-sig", newline="") as f:
    raw_rows = list(csv.DictReader(f))

stage1 = []
q_status_counts = Counter()
aq_status_counts = Counter()
combined_ref_counts = Counter()

for idx, r in enumerate(raw_rows):
    text = clean_text(r["text"])
    ans_raw = clean_preserve_double_space(r["answer"])
    opts_raw = [clean_text(o) for o in r["options"].split("|") if clean_text(o) != ""]

    # Deduplicate options while preserving order (exact case-insensitive)
    seen_opts = set()
    opts = []
    had_dup_opts = False
    for o in opts_raw:
        k = o.lower()
        if k in seen_opts:
            had_dup_opts = True
            continue
        seen_opts.add(k)
        opts.append(o)

    q_refs = parse_all_refs(r["quote"])
    aq_refs = parse_all_refs(r["ai_quote"])

    q_st = q_refs[0]["status"] if q_refs else "empty"
    aq_st = aq_refs[0]["status"] if aq_refs else "empty"
    q_status_counts[q_st] += 1
    aq_status_counts[aq_st] += 1

    # Also check if the question text itself mentions a Bible reference (e.g. "According to Matthew 9, ...")
    text_refs = [x for x in parse_all_refs(text) if x["status"] in ("exact", "chapter_only", "chapter_range")]

    # Determine initial best quote status
    valid_q = [x for x in q_refs if x["status"] in ("exact", "chapter_only", "chapter_range")]
    valid_aq = [x for x in aq_refs if x["status"] in ("exact", "chapter_only", "chapter_range")]

    if any(x["status"] == "exact" for x in valid_q):
        ref_tier = "exact_from_quote"
    elif any(x["status"] == "chapter_only" for x in valid_q) or any(x["status"] == "chapter_range" for x in valid_q):
        ref_tier = "chapter_from_quote"
    elif any(x["status"] == "exact" for x in valid_aq):
        ref_tier = "exact_from_ai_quote"
    elif any(x["status"] in ("chapter_only", "chapter_range") for x in valid_aq):
        ref_tier = "chapter_from_ai_quote"
    elif any(x["status"] == "exact" for x in text_refs):
        ref_tier = "exact_from_question_text"
    elif any(x["status"] in ("chapter_only", "chapter_range") for x in text_refs):
        ref_tier = "chapter_from_question_text"
    elif q_st == "book_only" or aq_st == "book_only":
        ref_tier = "book_only"
    elif q_st == "none_or_meta" or aq_st == "none_or_meta":
        ref_tier = "none_or_meta"
    else:
        ref_tier = "missing_or_unparseable"
    combined_ref_counts[ref_tier] += 1

    # Answer matching classification
    ans_single = clean_text(ans_raw)
    ans_norm = lambda x: re.sub(r"[\s]+", " ", x.strip().lower()).rstrip(".,;:")
    opt_by_exact = {o: o for o in opts}
    opt_by_lower = {o.lower(): o for o in opts}
    opt_by_norm = {ans_norm(o): o for o in opts}

    excel_err = bool(re.match(r"^#(VALUE|REF|NAME|DIV/0|N/A|NUM|NULL|SPILL|CALC)!?$", ans_single, re.I))

    if excel_err:
        ans_status = "excel_error"
        q_type = "unknown"
        matched_answers = []
    elif ans_single in opt_by_exact:
        ans_status = "exact_match"
        q_type = "true_false" if set(o.lower() for o in opts) in ({"true", "false"}, {"yes", "no"}) else "single_choice"
        matched_answers = [opt_by_exact[ans_single]]
    elif ans_single.lower() in opt_by_lower:
        ans_status = "case_match"
        q_type = "true_false" if set(o.lower() for o in opts) in ({"true", "false"}, {"yes", "no"}) else "single_choice"
        matched_answers = [opt_by_lower[ans_single.lower()]]
    elif ans_norm(ans_single) in opt_by_norm:
        ans_status = "punct_space_match"
        q_type = "single_choice"
        matched_answers = [opt_by_norm[ans_norm(ans_single)]]
    else:
        # Check multi-select separated by double space
        parts = [clean_text(p) for p in re.split(r"\s{2,}", ans_raw) if clean_text(p)]
        if len(parts) >= 2 and all(ans_norm(p) in opt_by_norm for p in parts):
            dedup_parts = []
            for p in parts:
                mo = opt_by_norm[ans_norm(p)]
                if mo not in dedup_parts:
                    dedup_parts.append(mo)
            if len(dedup_parts) == len(opts):
                ans_status = "multi_all_options_corrupt"
                q_type = "multi_select"
                matched_answers = dedup_parts
            elif len(dedup_parts) == 1:
                ans_status = "multi_corrupt_repeated"
                q_type = "single_choice"
                matched_answers = dedup_parts
            else:
                ans_status = "multi_select_candidate"
                q_type = "multi_select"
                matched_answers = dedup_parts
        else:
            # Check if multi-select where SOME parts matched (e.g. typo in one part)
            matched_parts = [opt_by_norm[ans_norm(p)] for p in parts if ans_norm(p) in opt_by_norm] if len(parts) >= 2 else []
            if len(parts) >= 2 and len(matched_parts) >= 1:
                ans_status = "multi_partial_match"
                q_type = "multi_select"
                matched_answers = matched_parts
            else:
                ans_status = "unmatched_needs_verify"
                q_type = "single_choice"
                matched_answers = []

    stage1.append({
        "row_id": idx,
        "text": text,
        "raw_answer": ans_raw,
        "options": opts,
        "had_dup_opts": had_dup_opts,
        "raw_quote": r["quote"],
        "raw_ai_quote": r["ai_quote"],
        "quote_refs": q_refs,
        "ai_quote_refs": aq_refs,
        "text_refs": text_refs,
        "ref_tier": ref_tier,
        "ans_status": ans_status,
        "q_type": q_type,
        "matched_answers": matched_answers,
    })

with open("data/work/stage1_normalized.json", "w", encoding="utf-8") as f:
    json.dump(stage1, f, ensure_ascii=False, indent=2)

print("=== STAGE 1 SUMMARY ===")
print(f"Total rows processed: {len(stage1)}")
print("\nRaw quote parsed status:", dict(q_status_counts))
print("Raw ai_quote parsed status:", dict(aq_status_counts))
print("\nCombined reference tier:")
for k, v in combined_ref_counts.most_common():
    print(f"  {k:28s}: {v}")

print("\nAnswer classification:")
ans_counts = Counter(x["ans_status"] for x in stage1)
for k, v in ans_counts.most_common():
    print(f"  {k:28s}: {v}")

# Inspect remaining missing_or_unparseable quotes
missing = [x for x in stage1 if x["ref_tier"] in ("missing_or_unparseable", "none_or_meta", "book_only")]
print(f"\nRows with book_only / none_or_meta / missing_or_unparseable: {len(missing)}")
by_raw = Counter((x["ref_tier"], clean_text(x["raw_quote"]), clean_text(x["raw_ai_quote"])) for x in missing)
for (tier, rq, raq), cnt in by_raw.most_common(30):
    print(f"  [{tier}] ({cnt:3d}x) quote={rq!r} | ai_quote={raq!r}")
