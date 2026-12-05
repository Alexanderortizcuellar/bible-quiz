import csv
import re
from collections import Counter

with open("data/raw/all-questions.csv", "r", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

print(f"Total rows: {len(rows)}")

# 1. Check sections of the CSV (every 500 rows)
print("\n=== CSV STRUCTURE BY 500-ROW BLOCKS ===")
for start in range(0, len(rows), 500):
    chunk = rows[start:start+500]
    has_q = sum(1 for r in chunk if r["quote"].strip())
    has_aq = sum(1 for r in chunk if r["ai_quote"].strip())
    exact_ans = sum(1 for r in chunk if r["answer"].strip() in [o.strip() for o in r["options"].split("|")])
    opt_lens = Counter(len([o for o in r["options"].split("|") if o.strip()]) for r in chunk)
    top_lens = opt_lens.most_common(3)
    sample_q = chunk[0]["quote"].strip() or f"[ai]{chunk[0]['ai_quote'].strip()}"
    print(f"Rows {start:5d}-{start+len(chunk)-1:5d}: quote={has_q:3d}, ai_quote={has_aq:3d}, exact_ans={exact_ans:3d}, opt_lens={top_lens}, sample_ref={sample_q!r}")

# 2. Check Excel errors in any column
print("\n=== EXCEL ERRORS ===")
excel_err_re = re.compile(r"^#(VALUE|REF|NAME|DIV/0|N/A|NUM|NULL|SPILL|CALC)!?$", re.I)
for col in ["text", "answer", "options", "quote", "ai_quote"]:
    errs = [(i, r[col]) for i, r in enumerate(rows) if excel_err_re.match(r[col].strip()) or "#VALUE!" in r[col] or "#REF!" in r[col] or "#NAME?" in r[col] or "#N/A" in r[col]]
    if errs:
        print(f"  Column '{col}': {len(errs)} rows. Samples: {errs[:10]}")

# 3. Check all unique weird quote values (non-standard)
print("\n=== DISTINCT WEIRD QUOTE PATTERNS ===")
weird_quotes = Counter()
for r in rows:
    q = r["quote"].strip()
    if not q:
        continue
    if re.search(r"answer all|the book of|the of the|quiz|question|test|http|www|\n|\r", q, re.I) or len(q) > 30:
        weird_quotes[q] += 1
print(f"Total distinct weird quotes (>30 chars or noise keywords): {len(weird_quotes)} (rows: {sum(weird_quotes.values())})")
for k, v in weird_quotes.most_common(30):
    print(f"  ({v:3d}x) {k!r}")

# 4. Check 2-option and 3-option questions
print("\n=== 2-OPTION QUESTIONS SAMPLE ===")
two_opts = [(i, r["text"], r["answer"], r["options"]) for i, r in enumerate(rows) if len([o for o in r["options"].split("|") if o.strip()]) == 2]
print(f"Total 2-option rows: {len(two_opts)}")
tf_count = sum(1 for _, _, _, opts in two_opts if set(o.strip().lower() for o in opts.split("|")) in ({"true", "false"}, {"yes", "no"}))
print(f"  True/False or Yes/No: {tf_count}")
print("  Non-T/F 2-option samples:")
non_tf = [x for x in two_opts if set(o.strip().lower() for o in x[3].split("|")) not in ({"true", "false"}, {"yes", "no"})]
for x in non_tf[:15]:
    print("   ", x)

print("\n=== 3-OPTION QUESTIONS SAMPLE ===")
three_opts = [(i, r["text"], r["answer"], r["options"]) for i, r in enumerate(rows) if len([o for o in r["options"].split("|") if o.strip()]) == 3]
print(f"Total 3-option rows: {len(three_opts)}")
for x in three_opts[:10]:
    print("   ", x)

# 5. Check special characters / whitespace issues
print("\n=== CHARACTER & ENCODING ISSUES ===")
nbsp = sum(1 for r in rows if "\xa0" in (r["text"] + r["answer"] + r["options"] + r["quote"] + r["ai_quote"]))
newlines = sum(1 for r in rows if "\n" in (r["text"] + r["answer"] + r["options"] + r["quote"] + r["ai_quote"]) or "\r" in (r["text"] + r["answer"] + r["options"] + r["quote"] + r["ai_quote"]))
smart_quotes = sum(1 for r in rows if any(c in (r["text"] + r["answer"] + r["options"]) for c in "\u2018\u2019\u201c\u201d\u2013\u2014"))
non_ascii = Counter()
for r in rows:
    for c in (r["text"] + r["answer"] + r["options"] + r["quote"] + r["ai_quote"]):
        if ord(c) > 127:
            non_ascii[c] += 1
print(f"Rows with NBSP (\\xa0): {nbsp}")
print(f"Rows with embedded newlines: {newlines}")
print(f"Rows with smart quotes/dashes: {smart_quotes}")
print(f"Top 20 non-ASCII chars: {[(c, hex(ord(c)), cnt) for c, cnt in non_ascii.most_common(20)]}")

# 6. Check rows where answer is not in options, grouped by row range!
print("\n=== ANSWER-NOT-IN-OPTIONS BY 1000-ROW BLOCKS ===")
for start in range(0, len(rows), 1000):
    chunk = rows[start:start+1000]
    not_in = sum(1 for r in chunk if r["answer"].strip() not in [o.strip() for o in r["options"].split("|")])
    print(f"  Rows {start:5d}-{start+len(chunk)-1:5d}: {not_in:4d} / {len(chunk)}")
