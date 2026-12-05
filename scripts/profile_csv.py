import csv
import sqlite3
import re
from collections import Counter, defaultdict

# 1. Inspect project.db completely
conn = sqlite3.connect("data/raw/project.db")
cur = conn.cursor()
print("=== ALL QUESTIONS IN project.db ===")
for row in cur.execute("SELECT * FROM question").fetchall():
    print(row)

print("\n=== BIBLE TABLE STATS ===")
books = cur.execute("SELECT book, COUNT(*), MIN(chapter), MAX(chapter) FROM bible GROUP BY book ORDER BY book").fetchall()
print(f"Total distinct books: {len(books)}")
print(f"First 5 books: {books[:5]}")
print(f"Last 5 books: {books[-5:]}")
# Check if there are any weird verses
weird = cur.execute("SELECT * FROM bible WHERE book < 1 OR book > 66 OR chapter < 1 OR verse < 1 OR text IS NULL OR trim(text) = ''").fetchall()
print(f"Weird bible rows: {len(weird)}")
if weird:
    print("Sample weird:", weird[:5])

# 2. Inspect CSV completely
print("\n=== CSV FULL ANALYSIS ===")
with open("data/raw/all-questions.csv", "r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    print("Headers:", reader.fieldnames)
    rows = list(reader)

print(f"Total CSV rows: {len(rows)}")

# Check malformed rows (None keys or None values)
bad_cols = [i for i, r in enumerate(rows) if None in r or any(v is None for v in r.values())]
print(f"Rows with column count mismatch: {len(bad_cols)}")
if bad_cols:
    for idx in bad_cols[:5]:
        print(f"  Row {idx}: {rows[idx]}")

# Check empty fields
for col in reader.fieldnames:
    empty = sum(1 for r in rows if not (r.get(col) or "").strip())
    print(f"Empty '{col}': {empty}")

# Check answer in options!
exact_in_opts = 0
ci_in_opts = 0
strip_punct_in_opts = 0
not_in_opts = []
opt_counts = Counter()
dup_opts_rows = []

for i, r in enumerate(rows):
    ans = (r.get("answer") or "").strip()
    opts_raw = (r.get("options") or "").strip()
    opts = [o.strip() for o in opts_raw.split("|") if o.strip() != ""] if opts_raw else []
    opt_counts[len(opts)] += 1
    if len(opts) != len(set(o.lower() for o in opts)):
        dup_opts_rows.append((i, ans, opts))
    if ans in opts:
        exact_in_opts += 1
    elif ans.lower() in [o.lower() for o in opts]:
        ci_in_opts += 1
    else:
        # check stripping trailing period/punctuation or substring
        not_in_opts.append((i, r.get("text", ""), ans, opts, r.get("quote", ""), r.get("ai_quote", "")))

print(f"\nOption count distribution: {dict(sorted(opt_counts.items()))}")
print(f"Rows with duplicate options: {len(dup_opts_rows)}")
print(f"Answer exact match in options: {exact_in_opts}")
print(f"Answer case-insensitive only match in options: {ci_in_opts}")
print(f"Answer NOT in options: {len(not_in_opts)}")
print("Sample 20 where answer NOT in options:")
for item in not_in_opts[:20]:
    print(f"  Row {item[0]}: Q={item[1][:60]!r} | A={item[2]!r} | Opts={item[3]}")

# Check duplicate questions
q_texts = Counter((r.get("text") or "").strip().lower() for r in rows)
dups = {k: v for k, v in q_texts.items() if v > 1}
print(f"\nUnique lowercased question texts: {len(q_texts)}")
print(f"Duplicate question texts: {len(dups)} (total extra rows: {sum(v - 1 for v in dups.values())})")
print("Top 15 duplicated questions:")
for k, v in sorted(dups.items(), key=lambda x: -x[1])[:15]:
    print(f"  ({v}x) {k[:100]}")

# Check exact duplicate (text, answer)
qa_pairs = Counter(((r.get("text") or "").strip().lower(), (r.get("answer") or "").strip().lower()) for r in rows)
qa_dups = {k: v for k, v in qa_pairs.items() if v > 1}
print(f"Duplicate (text, answer) pairs: {len(qa_dups)} (total extra rows: {sum(v - 1 for v in qa_dups.values())})")

# Check quote vs ai_quote
same_quote = 0
diff_quote = 0
quote_empty_ai_has = 0
quote_has_ai_empty = 0
both_empty = 0
diff_samples = []

for i, r in enumerate(rows):
    q = (r.get("quote") or "").strip()
    aq = (r.get("ai_quote") or "").strip()
    if not q and not aq:
        both_empty += 1
    elif not q and aq:
        quote_empty_ai_has += 1
    elif q and not aq:
        quote_has_ai_empty += 1
    elif q == aq:
        same_quote += 1
    else:
        diff_quote += 1
        if len(diff_samples) < 30:
            diff_samples.append((i, q, aq, (r.get("text") or "")[:60]))

print(f"\nQuote comparison:")
print(f"  Same (non-empty): {same_quote}")
print(f"  Different (both non-empty): {diff_quote}")
print(f"  quote empty, ai_quote non-empty: {quote_empty_ai_has}")
print(f"  quote non-empty, ai_quote empty: {quote_has_ai_empty}")
print(f"  Both empty: {both_empty}")
print("Sample quote vs ai_quote differences:")
for s in diff_samples:
    print(f"  Row {s[0]}: quote={s[1]!r} | ai_quote={s[2]!r} | Q={s[3]!r}")
