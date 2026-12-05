import sqlite3
import csv
from collections import Counter

print("=== SQLITE DB ===")
conn = sqlite3.connect("data/raw/project.db")
cur = conn.cursor()
tables = cur.execute("SELECT name, sql FROM sqlite_master WHERE type='table'").fetchall()
for name, sql in tables:
    cnt = cur.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
    print(f"Table: {name} ({cnt} rows)")
    print(sql)
    sample = cur.execute(f'SELECT * FROM "{name}" LIMIT 5').fetchall()
    for s in sample:
        print("  ", s)
    print()

print("=== CSV FILE ===")
with open("data/raw/all-questions.csv", "rb") as f:
    raw_bytes = f.read()

print("Byte size:", len(raw_bytes))
print("Starts with UTF-8 BOM:", raw_bytes.startswith(b"\xef\xbb\xbf"))
for enc in ["utf-8-sig", "utf-8", "cp1252", "latin-1"]:
    try:
        text = raw_bytes.decode(enc)
        print(f"Decoded cleanly with: {enc}")
        break
    except UnicodeDecodeError as e:
        print(f"Failed {enc}: {e}")

lines = text.splitlines()
print(f"Total lines in text: {len(lines)}")
for i in range(min(10, len(lines))):
    print(f"Line {i}: {lines[i][:200]}")

# Try parsing with csv module
for delim in [",", ";", "\t"]:
    rows = list(csv.reader(text.splitlines(), delimiter=delim))
    col_counts = Counter(len(r) for r in rows[:100])
    print(f"Delimiter {repr(delim)} -> col counts in first 100 rows: {col_counts}")
