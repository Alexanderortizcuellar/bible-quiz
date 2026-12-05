import csv
import json
import re
import sqlite3
from collections import Counter, defaultdict

# Load Bible bounds from project.db and book names from books.json
conn = sqlite3.connect("data/raw/quizeditor_project.db")
cur = conn.cursor()

book_rows = cur.execute("SELECT id, short_name, long_name FROM book ORDER BY id").fetchall()
book_id_to_name = {r[0]: r[2] for r in book_rows}

# Build max chapter and max verse per (book_id, chapter)
bible_bounds = defaultdict(dict)  # book_id -> {chapter: max_verse}
for b, c, v in cur.execute("SELECT book, chapter, MAX(verse) FROM bible GROUP BY book, chapter").fetchall():
    bible_bounds[b][c] = v

# Build comprehensive book name alias map
ALIASES = {}
for bid, short_n, long_n in book_rows:
    for variant in [long_n, short_n]:
        ALIASES[variant.lower()] = bid
        ALIASES[variant.lower().replace(" ", "")] = bid

extra_aliases = {
    "gen": 1, "ge": 1, "gn": 1, "genesis": 1,
    "exod": 2, "exo": 2, "ex": 2, "exodus": 2,
    "lev": 3, "le": 3, "lv": 3, "leviticus": 3,
    "num": 4, "nu": 4, "nm": 4, "nb": 4, "numbers": 4,
    "deut": 5, "deu": 5, "dt": 5, "deuteronomy": 5,
    "josh": 6, "jos": 6, "jsh": 6, "joshua": 6,
    "judg": 7, "jdg": 7, "jg": 7, "jdgs": 7, "judges": 7,
    "ruth": 8, "rth": 8, "ru": 8,
    "1 sam": 9, "1sam": 9, "1 sa": 9, "1sa": 9, "1 samuel": 9, "i samuel": 9, "i sam": 9, "1st samuel": 9,
    "2 sam": 10, "2sam": 10, "2 sa": 10, "2sa": 10, "2 samuel": 10, "ii samuel": 10, "ii sam": 10, "2nd samuel": 10,
    "1 kings": 11, "1kings": 11, "1 kgs": 11, "1kgs": 11, "1 ki": 11, "1ki": 11, "i kings": 11, "1st kings": 11, "1 king": 11,
    "2 kings": 12, "2kings": 12, "2 kgs": 12, "2kgs": 12, "2 ki": 12, "2ki": 12, "ii kings": 12, "2nd kings": 12, "2 king": 12,
    "1 chron": 13, "1chron": 13, "1 chr": 13, "1chr": 13, "1 ch": 13, "1ch": 13, "1 chronicles": 13, "i chronicles": 13, "1st chronicles": 13,
    "2 chron": 14, "2chron": 14, "2 chr": 14, "2chr": 14, "2 ch": 14, "2ch": 14, "2 chronicles": 14, "ii chronicles": 14, "2nd chronicles": 14,
    "ezra": 15, "ezr": 15,
    "neh": 16, "ne": 16, "nehemiah": 16,
    "esth": 17, "est": 17, "es": 17, "esther": 17,
    "job": 18, "jb": 18,
    "ps": 19, "psa": 19, "psalm": 19, "psalms": 19, "pss": 19, "psm": 19,
    "prov": 20, "pro": 20, "pr": 20, "prv": 20, "proverbs": 20, "proverb": 20,
    "eccl": 21, "ecc": 21, "ec": 21, "eccles": 21, "ecclesiastes": 21, "qoh": 21,
    "song": 22, "song of solomon": 22, "song of songs": 22, "sos": 22, "ss": 22, "sng": 22, "cant": 22, "songs": 22, "songs of solomon": 22,
    "isa": 23, "is": 23, "isaiah": 23,
    "jer": 24, "je": 24, "jr": 24, "jeremiah": 24,
    "lam": 25, "la": 25, "lamentations": 25,
    "ezek": 26, "eze": 26, "ezk": 26, "ezekiel": 26,
    "dan": 27, "da": 27, "dn": 27, "daniel": 27,
    "hos": 28, "ho": 28, "hosea": 28,
    "joel": 29, "jl": 29, "joe": 29,
    "amos": 30, "am": 30, "amo": 30,
    "obad": 31, "ob": 31, "oba": 31, "obadiah": 31,
    "jonah": 32, "jon": 32, "jnh": 32,
    "mic": 33, "mi": 33, "micah": 33,
    "nah": 34, "na": 34, "nahum": 34,
    "hab": 35, "hb": 35, "habakkuk": 35,
    "zeph": 36, "zep": 36, "zp": 36, "zephaniah": 36,
    "hag": 37, "hg": 37, "haggai": 37,
    "zech": 38, "zec": 38, "zc": 38, "zechariah": 38,
    "mal": 39, "ml": 39, "malachi": 39,
    "matt": 40, "mat": 40, "mt": 40, "matthew": 40,
    "mark": 41, "mrk": 41, "mk": 41, "mr": 41,
    "luke": 42, "luk": 42, "lk": 42,
    "john": 43, "joh": 43, "jn": 43, "jhn": 43,
    "acts": 44, "act": 44, "ac": 44,
    "rom": 45, "ro": 45, "rm": 45, "romans": 45,
    "1 cor": 46, "1cor": 46, "1 co": 46, "1co": 46, "1 corinthians": 46, "i corinthians": 46, "1st corinthians": 46,
    "2 cor": 47, "2cor": 47, "2 co": 47, "2co": 47, "2 corinthians": 47, "ii corinthians": 47, "2nd corinthians": 47,
    "gal": 48, "ga": 48, "galatians": 48,
    "eph": 49, "ephes": 49, "ephesians": 49,
    "phil": 50, "php": 50, "pp": 50, "philippians": 50,
    "col": 51, "co": 51, "colossians": 51,
    "1 thess": 52, "1thess": 52, "1 th": 52, "1th": 52, "1 thes": 52, "1thes": 52, "1 thessalonians": 52, "i thessalonians": 52,
    "2 thess": 53, "2thess": 53, "2 th": 53, "2th": 53, "2 thes": 53, "2thes": 53, "2 thessalonians": 53, "ii thessalonians": 53,
    "1 tim": 54, "1tim": 54, "1 ti": 54, "1ti": 54, "1 timothy": 54, "i timothy": 54,
    "2 tim": 55, "2tim": 55, "2 ti": 55, "2ti": 55, "2 timothy": 55, "ii timothy": 55,
    "titus": 56, "tit": 56, "ti": 56,
    "philem": 57, "phm": 57, "pm": 57, "philemon": 57, "phlm": 57,
    "heb": 58, "hebrews": 58,
    "jas": 59, "jam": 59, "jm": 59, "james": 59,
    "1 pet": 60, "1pet": 60, "1 pe": 60, "1pe": 60, "1 pt": 60, "1pt": 60, "1 peter": 60, "i peter": 60,
    "2 pet": 61, "2pet": 61, "2 pe": 61, "2pe": 61, "2 pt": 61, "2pt": 61, "2 peter": 61, "ii peter": 61,
    "1 john": 62, "1john": 62, "1 jn": 62, "1jn": 62, "1 joh": 62, "1joh": 62, "i john": 62,
    "2 john": 63, "2john": 63, "2 jn": 63, "2jn": 63, "2 joh": 63, "2joh": 63, "ii john": 63,
    "3 john": 64, "3john": 64, "3 jn": 64, "3jn": 64, "3 joh": 64, "3joh": 64, "iii john": 64,
    "jude": 65, "jud": 65, "jd": 65,
    "rev": 66, "re": 66, "rv": 66, "revelation": 66, "revelations": 66,
}
ALIASES.update(extra_aliases)

# Single-chapter books: Obadiah(31), Philemon(57), 2 John(63), 3 John(64), Jude(65)
SINGLE_CHAPTER_BOOKS = {31, 57, 63, 64, 65}

REF_RE = re.compile(
    r"^\s*((?:[1-3]|I{1,3})\s*[A-Za-z][A-Za-z\s\.]*?|[A-Za-z][A-Za-z\s\.]*?)\s+(\d+)(?:\s*:\s*(\d+)(?:\s*[-–—]\s*(?:(\d+)\s*:\s*)?(\d+))?(?:\s*,\s*[\d\s\-–—,:]+)?)?(?:\s*[-–—]\s*(\d+))?\s*$"
)

def parse_quote(q):
    q = (q or "").strip()
    if not q:
        return ("empty", None)
    # Check for multi-ref separated by ; or , or & or and
    m = REF_RE.match(q)
    if not m:
        # Check if just book name
        bn = q.rstrip(".").lower().strip()
        if bn in ALIASES:
            return ("book_only", (ALIASES[bn],))
        return ("unparseable", q)
    book_raw = re.sub(r"\s+", " ", m.group(1).replace(".", "").strip()).lower()
    if book_raw not in ALIASES:
        return ("unknown_book", (book_raw, q))
    bid = ALIASES[book_raw]
    ch1 = int(m.group(2))
    v1 = int(m.group(3)) if m.group(3) else None
    ch2 = int(m.group(4)) if m.group(4) else None
    v2 = int(m.group(5)) if m.group(5) else None
    ch_end = int(m.group(6)) if m.group(6) else None

    if v1 is None:
        if bid in SINGLE_CHAPTER_BOOKS and ch1 <= bible_bounds[bid][1]:
            return ("valid_single_ch_verse", (bid, 1, ch1, ch_end))
        if ch1 in bible_bounds[bid]:
            return ("chapter_only", (bid, ch1, ch_end))
        return ("invalid_chapter", (bid, ch1, q))
    # Validate chapter and verse bounds
    if ch1 not in bible_bounds[bid]:
        return ("invalid_chapter", (bid, ch1, q))
    if v1 < 1 or v1 > bible_bounds[bid][ch1]:
        return ("invalid_verse", (bid, ch1, v1, q))
    if ch2 is not None:
        if ch2 not in bible_bounds[bid] or (v2 is not None and v2 > bible_bounds[bid][ch2]):
            return ("invalid_end_ref", (bid, ch1, v1, ch2, v2, q))
    elif v2 is not None:
        if v2 > bible_bounds[bid][ch1]:
            return ("invalid_end_verse", (bid, ch1, v1, v2, q))
    return ("valid_exact", (bid, ch1, v1, ch2, v2))

with open("data/raw/all-questions.csv", "r", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

print("=== 1. QUOTE & AI_QUOTE PARSING ===")
q_stats = Counter()
aq_stats = Counter()
q_samples = defaultdict(list)
aq_samples = defaultdict(list)
effective_stats = Counter()

for i, r in enumerate(rows):
    qs, qd = parse_quote(r["quote"])
    aqs, aqd = parse_quote(r["ai_quote"])
    q_stats[qs] += 1
    aq_stats[aqs] += 1
    if len(q_samples[qs]) < 15:
        q_samples[qs].append((i, r["quote"]))
    if len(aq_samples[aqs]) < 15:
        aq_samples[aqs].append((i, r["ai_quote"]))
    # Effective status if combining quote + ai_quote
    valid_set = {"valid_exact", "valid_single_ch_verse"}
    if qs in valid_set:
        eff = "has_valid_quote"
    elif aqs in valid_set:
        eff = "only_valid_ai_quote"
    elif qs == "chapter_only" or aqs == "chapter_only":
        eff = "chapter_only"
    elif qs == "book_only" or aqs == "book_only":
        eff = "book_only"
    elif qs == "empty" and aqs == "empty":
        eff = "both_empty"
    else:
        eff = f"problem({qs}|{aqs})"
    effective_stats[eff] += 1

print("quote stats:", dict(q_stats))
for k, v in q_samples.items():
    if k not in ("valid_exact", "empty"):
        print(f"  quote [{k}] samples: {v[:10]}")

print("\nai_quote stats:", dict(aq_stats))
for k, v in aq_samples.items():
    if k not in ("valid_exact", "empty"):
        print(f"  ai_quote [{k}] samples: {v[:10]}")

print("\nCombined effective quote coverage:")
for k, v in effective_stats.most_common():
    print(f"  {k}: {v}")

print("\n=== 2. ANSWER vs OPTIONS DEEP BREAKDOWN ===")
ans_cats = Counter()
ans_samples = defaultdict(list)

def norm(s):
    s = s.strip().lower()
    s = re.sub(r"\s+", " ", s)
    s = s.rstrip(".")
    return s

for i, r in enumerate(rows):
    ans = r["answer"].strip()
    opts = [o.strip() for o in r["options"].split("|") if o.strip() != ""]
    if ans in opts:
        ans_cats["exact_match"] += 1
        continue
    if ans.lower() in [o.lower() for o in opts]:
        ans_cats["case_only_diff"] += 1
        continue
    if norm(ans) in [norm(o) for o in opts]:
        ans_cats["punct_or_space_diff"] += 1
        if len(ans_samples["punct_or_space_diff"]) < 8:
            ans_samples["punct_or_space_diff"].append((i, ans, opts))
        continue
    # Check multi-answer separated by double space ("  ")
    if "  " in ans:
        parts = [p.strip() for p in re.split(r"\s{2,}", ans) if p.strip()]
        opt_norm_set = {norm(o) for o in opts}
        if len(parts) >= 2 and all(norm(p) in opt_norm_set for p in parts):
            if len(parts) == len(opts):
                ans_cats["multi_select_ALL_options"] += 1
                if len(ans_samples["multi_select_ALL_options"]) < 8:
                    ans_samples["multi_select_ALL_options"].append((i, r["text"], ans, opts))
            else:
                ans_cats["multi_select_double_space"] += 1
                if len(ans_samples["multi_select_double_space"]) < 8:
                    ans_samples["multi_select_double_space"].append((i, r["text"], ans, opts))
            continue
    # Check if exactly one option is contained inside answer (verbose AI answer!)
    contained = [o for o in opts if len(o) >= 2 and norm(o) in norm(ans)]
    if len(contained) == 1:
        ans_cats["verbose_answer_contains_1_opt"] += 1
        if len(ans_samples["verbose_answer_contains_1_opt"]) < 10:
            ans_samples["verbose_answer_contains_1_opt"].append((i, r["text"][:60], ans[:90], contained[0], opts))
        continue
    # Check if answer is contained inside exactly one option (e.g. "120" in "120 years")
    in_opt = [o for o in opts if len(ans) >= 1 and norm(ans) in norm(o)]
    if len(in_opt) == 1:
        ans_cats["short_answer_in_1_opt"] += 1
        if len(ans_samples["short_answer_in_1_opt"]) < 10:
            ans_samples["short_answer_in_1_opt"].append((i, r["text"][:60], ans, in_opt[0], opts))
        continue
    # Check fuzzy match (edit distance / token overlap)
    ans_cats["unmatched_other"] += 1
    if len(ans_samples["unmatched_other"]) < 25:
        ans_samples["unmatched_other"].append((i, r["text"][:70], ans[:90], opts))

for k, v in ans_cats.most_common():
    print(f"  {k}: {v}")
for k, samples in ans_samples.items():
    print(f"\n  --- Samples of {k} ---")
    for s in samples:
        print("   ", s)

print("\n=== 3. TEXT QUALITY & ANOMALIES ===")
weird_q = Counter()
samples_weird = defaultdict(list)
for i, r in enumerate(rows):
    t = r["text"].strip()
    a = r["answer"].strip()
    opts = [o.strip() for o in r["options"].split("|") if o.strip() != ""]
    if len(t) < 15:
        weird_q["very_short_question(<15)"] += 1
        if len(samples_weird["very_short_question(<15)"]) < 10:
            samples_weird["very_short_question(<15)"].append((i, t, a))
    if re.search(r"&[a-z]+;|&#\d+;|<[^>]+>", t + a + r["options"]):
        weird_q["html_entities_or_tags"] += 1
        if len(samples_weird["html_entities_or_tags"]) < 10:
            samples_weird["html_entities_or_tags"].append((i, t[:80], a[:50]))
    if re.search(r"\.{4,}|_{3,}", t):
        weird_q["fill_in_blank"] += 1
    if re.search(r"\b(becasue|teh|waht|wich|accroding|pharoah|isreal|isrealites|soloman|abramham|moses')\b", (t + " " + a + " " + r["options"]).lower()):
        weird_q["common_typos"] += 1
    if re.search(r"^(around that time|at that time|then |after that|what else|apart from that|who else|how did he|what did he|where did he|why did he|what did she|who did he|what happened next|in the above)", t.lower()):
        weird_q["context_dependent_pronoun_or_ref"] += 1
        if len(samples_weird["context_dependent_pronoun_or_ref"]) < 15:
            samples_weird["context_dependent_pronoun_or_ref"].append((i, t[:90], r["quote"] or r["ai_quote"]))
    if any(k in a.lower() for k in ["according to", "the bible says", "in the passage", "as mentioned"]):
        weird_q["ai_verbose_answer_phrase"] += 1
    if len(opts) != 4:
        weird_q[f"non_4_options(len={len(opts)})"] += 1

for k, v in weird_q.most_common():
    print(f"  {k}: {v}")
for k, samples in samples_weird.items():
    print(f"\n  --- Samples of {k} ---")
    for s in samples:
        print("   ", s)
