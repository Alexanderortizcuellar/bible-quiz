"""
Build compact, production-ready static JSON data bundles in public/data/
from data/clean/bible_quiz.db for zero-backend GitHub Pages deployment.
"""
import gzip
import json
import os
import sqlite3

os.makedirs("public/data", exist_ok=True)

conn = sqlite3.connect("data/clean/bible_quiz.db")
cur = conn.cursor()

# 1. Build meta.json
books = []
for row in cur.execute("""
    SELECT id, short_name, long_name, testament, category, color, chapters, question_count
    FROM books ORDER BY id
""").fetchall():
    books.append({
        "id": row[0],
        "short": row[1],
        "name": row[2],
        "testament": row[3],
        "category": row[4],
        "color": row[5],
        "chapters": row[6],
        "count": row[7],
    })

cat_order = [
    "Pentateuch",
    "History",
    "Poetry & Wisdom",
    "Major Prophets",
    "Minor Prophets",
    "Gospels",
    "Acts",
    "Pauline Epistles",
    "General Epistles",
    "Revelation",
    "General Bible",
]
cat_counts = dict(cur.execute("""
    SELECT COALESCE(b.category, 'General Bible'), COUNT(*)
    FROM questions q LEFT JOIN books b ON q.book_id = b.id
    GROUP BY COALESCE(b.category, 'General Bible')
""").fetchall())

categories = [{"name": c, "count": cat_counts.get(c, 0)} for c in cat_order if cat_counts.get(c, 0) > 0]
type_counts = dict(cur.execute("SELECT question_type, COUNT(*) FROM questions GROUP BY question_type").fetchall())
testament_counts = dict(cur.execute("SELECT testament, COUNT(*) FROM questions GROUP BY testament").fetchall())
total_q = cur.execute("SELECT COUNT(*) FROM questions").fetchone()[0]

meta = {
    "version": 1,
    "totalQuestions": total_q,
    "books": books,
    "categories": categories,
    "typeCounts": type_counts,
    "testamentCounts": testament_counts,
}

meta_str = json.dumps(meta, ensure_ascii=False, separators=(",", ":"))
with open("public/data/meta.json", "w", encoding="utf-8") as f:
    f.write(meta_str)

# 2. Build compact questions.json
TYPE_MAP = {"single_choice": 0, "multi_select": 1, "true_false": 2}
questions = []
for row in cur.execute("""
    SELECT id, question, options_json, answer_indices_json, question_type,
           quote, book_id, chapter, verse_text
    FROM questions
    ORDER BY id
""").fetchall():
    qid, qtext, opts_j, ans_j, qtype, quote, book_id, chapter, vtext = row
    if vtext and len(vtext) > 750:
        vtext = vtext[:747].rstrip() + "..."
    questions.append({
        "i": qid,
        "q": qtext,
        "o": json.loads(opts_j),
        "a": json.loads(ans_j),
        "t": TYPE_MAP[qtype],
        "r": quote,
        "b": book_id or 0,
        "c": chapter or 0,
        "v": vtext or "",
    })

q_str = json.dumps(questions, ensure_ascii=False, separators=(",", ":"))
with open("public/data/questions.json", "w", encoding="utf-8") as f:
    f.write(q_str)

raw_bytes = len(q_str.encode("utf-8"))
gz_bytes = len(gzip.compress(q_str.encode("utf-8"), compresslevel=9))
print(f"public/data/meta.json      : {len(meta_str.encode('utf-8'))/1024:.1f} KB")
print(f"public/data/questions.json : {raw_bytes/1024/1024:.2f} MB raw ({gz_bytes/1024:.1f} KB gzipped over GitHub Pages)")
print(f"Exported {len(questions)} compact questions cleanly!")
