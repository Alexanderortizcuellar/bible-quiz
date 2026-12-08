"""
Consolidate all 161 Spanish translation batches + authentic RVR1960 Bible verses
into data/bible_quiz.db, export clean data/questions_es.{csv,json}, and rebuild
compact bilingual web bundles in public/data/ (meta.json, questions_en.json, questions_es.json).
"""
import csv
import gzip
import json
import os
import sqlite3

SCRATCH_DIR = r"C:\Users\ASUS\.gemini\antigravity-cli\brain\b7827d8a-a0cd-4005-8af8-a6f89cd6063b\scratch\es_work"
OUT_DIR = os.path.join(SCRATCH_DIR, "translated")

manifest = json.load(open(os.path.join(SCRATCH_DIR, "manifest.json"), encoding="utf-8"))
rv60_lookup = {
    int(k): v
    for k, v in json.load(open(os.path.join(SCRATCH_DIR, "rv60_lookup.json"), encoding="utf-8")).items()
}

# 1. Load all 161 translated Spanish batches
es_by_id = {}
for b in manifest["batches"]:
    p = os.path.join(OUT_DIR, f"batch_{b['batch_id']:04d}.json")
    data = json.load(open(p, encoding="utf-8"))
    for it in data["items"]:
        es_by_id[int(it["id"])] = it

print(f"Loaded {len(es_by_id)} Spanish translations")

# 2. Load English questions & bilingual book metadata from data/bible_quiz.db
db = sqlite3.connect("data/bible_quiz.db")
cur = db.cursor()

books = {}
books_list = []
for row in cur.execute("""
    SELECT id, short_name, long_name, testament, category, color, chapters, question_count,
           short_name_es, long_name_es, testament_es, category_es
    FROM books ORDER BY id
""").fetchall():
    bid, s_en, l_en, t_en, c_en, color, chs, qcnt, s_es, l_es, t_es, c_es = row
    bobj = {
        "id": bid,
        "short": s_en,
        "name": l_en,
        "shortEs": s_es,
        "nameEs": l_es,
        "testament": t_en,
        "testamentEs": t_es,
        "category": c_en,
        "categoryEs": c_es,
        "color": color,
        "chapters": chs,
        "count": qcnt,
    }
    books[bid] = bobj
    books_list.append(bobj)

en_rows = cur.execute("""
    SELECT id, source_row_id, question, question_type, options_json, answer_indices_json,
           quote, quote_precision, book_id, book_name, testament, chapter, verse_start, verse_end, verse_text
    FROM questions ORDER BY id
""").fetchall()

assert len(es_by_id) == len(en_rows) == 10416, f"Count mismatch: es={len(es_by_id)}, en={len(en_rows)}"

# 3. Validate and prepare questions_es rows
cur.executescript("""
DROP TABLE IF EXISTS questions_es;
CREATE TABLE questions_es (
    id INTEGER PRIMARY KEY REFERENCES questions(id),
    question TEXT NOT NULL,
    options_json TEXT NOT NULL,
    options_pipe TEXT NOT NULL,
    answer TEXT NOT NULL,
    quote TEXT NOT NULL,
    book_name TEXT,
    testament TEXT NOT NULL,
    verse_text TEXT NOT NULL
);
""")

TYPE_MAP = {"single_choice": 0, "multi_select": 1, "true_false": 2}
web_en = []
web_es = []
export_es_json = []
export_es_csv_rows = []
sql_es_rows = []

for row in en_rows:
    (qid, src_id, q_en, qtype, opts_en_j, ans_idx_j, quote_en, prec,
     bid, bname_en, test_en, ch, v1, v2, vtext_en) = row

    opts_en = json.loads(opts_en_j)
    ans_idx = json.loads(ans_idx_j)
    es_it = es_by_id[qid]
    q_es = es_it["q"].strip()
    opts_es = [s.strip() for s in es_it["o"]]

    assert q_es, f"Empty Spanish question on id={qid}"
    assert len(opts_es) == len(opts_en), f"Option count mismatch on id={qid}: {len(opts_es)} != {len(opts_en)}"
    assert all(opts_es), f"Empty Spanish option on id={qid}"

    rv_info = rv60_lookup[qid]
    quote_es = rv_info["ref_es"]
    vtext_es = rv_info["rv60_full"]
    bname_es = books[bid]["nameEs"] if bid else None
    test_es = books[bid]["testamentEs"] if bid else "General"
    ans_es_list = [opts_es[i] for i in ans_idx]
    ans_es_str = " | ".join(ans_es_list)

    sql_es_rows.append((
        qid, q_es, json.dumps(opts_es, ensure_ascii=False), "|".join(opts_es),
        ans_es_str, quote_es, bname_es, test_es, vtext_es,
    ))

    vtext_en_trim = (vtext_en[:747].rstrip() + "...") if (vtext_en and len(vtext_en) > 750) else (vtext_en or "")
    vtext_es_trim = (vtext_es[:747].rstrip() + "...") if (vtext_es and len(vtext_es) > 750) else (vtext_es or "")

    web_en.append({
        "i": qid, "q": q_en, "o": opts_en, "a": ans_idx, "t": TYPE_MAP[qtype],
        "r": quote_en, "b": bid or 0, "c": ch or 0, "v": vtext_en_trim,
    })
    web_es.append({
        "i": qid, "q": q_es, "o": opts_es, "a": ans_idx, "t": TYPE_MAP[qtype],
        "r": quote_es, "b": bid or 0, "c": ch or 0, "v": vtext_es_trim,
    })

    export_es_json.append({
        "id": qid,
        "source_row_id": src_id,
        "question": q_es,
        "question_type": qtype,
        "options": opts_es,
        "answer_indices": ans_idx,
        "answers": ans_es_list,
        "quote": quote_es,
        "quote_precision": prec,
        "book_id": bid,
        "book_name": bname_es,
        "testament": test_es,
        "chapter": ch,
        "verse_start": v1,
        "verse_end": v2,
        "verse_text": vtext_es,
    })

    export_es_csv_rows.append({
        "id": qid,
        "source_row_id": src_id,
        "question": q_es,
        "question_type": qtype,
        "answer": ans_es_str,
        "answer_indices": json.dumps(ans_idx),
        "options": "|".join(opts_es),
        "option_count": len(opts_es),
        "quote": quote_es,
        "quote_precision": prec,
        "book_id": bid or "",
        "book_name": bname_es or "",
        "testament": test_es,
        "chapter": ch or "",
        "verse_start": v1 or "",
        "verse_end": v2 or "",
        "verse_text": vtext_es,
    })

cur.executemany("INSERT INTO questions_es VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", sql_es_rows)
db.commit()

# 4. Write clean data/questions_es.csv and data/questions_es.json
es_csv_fields = [
    "id", "source_row_id", "question", "question_type", "answer",
    "answer_indices", "options", "option_count", "quote", "quote_precision",
    "book_id", "book_name", "testament", "chapter", "verse_start", "verse_end", "verse_text",
]
with open("data/questions_es.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=es_csv_fields)
    w.writeheader()
    w.writerows(export_es_csv_rows)

with open("data/questions_es.json", "w", encoding="utf-8") as f:
    json.dump(export_es_json, f, ensure_ascii=False, indent=2)

# 5. Rebuild public/data/ bilingual static web bundles
os.makedirs("public/data", exist_ok=True)
old_q = "public/data/questions.json"
if os.path.exists(old_q):
    os.remove(old_q)

cat_pairs = [
    ("Pentateuch", "Pentateuco"),
    ("History", "Libros Históricos"),
    ("Poetry & Wisdom", "Poesía y Sabiduría"),
    ("Major Prophets", "Profetas Mayores"),
    ("Minor Prophets", "Profetas Menores"),
    ("Gospels", "Evangelios"),
    ("Acts", "Hechos"),
    ("Pauline Epistles", "Epístolas Paulinas"),
    ("General Epistles", "Epístolas Generales"),
    ("Revelation", "Apocalipsis"),
    ("General Bible", "Biblia General"),
]
cat_counts = dict(cur.execute("""
    SELECT COALESCE(b.category, 'General Bible'), COUNT(*)
    FROM questions q LEFT JOIN books b ON q.book_id = b.id
    GROUP BY COALESCE(b.category, 'General Bible')
""").fetchall())

categories = [
    {"name": en, "nameEs": es, "count": cat_counts.get(en, 0)}
    for en, es in cat_pairs
    if cat_counts.get(en, 0) > 0
]

type_counts = dict(cur.execute("SELECT question_type, COUNT(*) FROM questions GROUP BY question_type").fetchall())
testament_counts = dict(cur.execute("SELECT testament, COUNT(*) FROM questions GROUP BY testament").fetchall())

meta = {
    "version": 2,
    "totalQuestions": len(en_rows),
    "books": books_list,
    "categories": categories,
    "typeCounts": type_counts,
    "testamentCounts": testament_counts,
}

meta_str = json.dumps(meta, ensure_ascii=False, separators=(",", ":"))
en_str = json.dumps(web_en, ensure_ascii=False, separators=(",", ":"))
es_str = json.dumps(web_es, ensure_ascii=False, separators=(",", ":"))

with open("public/data/meta.json", "w", encoding="utf-8") as f:
    f.write(meta_str)
with open("public/data/questions_en.json", "w", encoding="utf-8") as f:
    f.write(en_str)
with open("public/data/questions_es.json", "w", encoding="utf-8") as f:
    f.write(es_str)

en_gz = len(gzip.compress(en_str.encode("utf-8"), 9)) / 1024
es_gz = len(gzip.compress(es_str.encode("utf-8"), 9)) / 1024

print("\n=== BILINGUAL BUILD SUMMARY ===")
print(f"data/bible_quiz.db          : {os.path.getsize('data/bible_quiz.db')/1024/1024:.2f} MB (EN ESV + ES RVR1960)")
print(f"public/data/meta.json       : {len(meta_str.encode('utf-8'))/1024:.1f} KB")
print(f"public/data/questions_en.json: {len(en_str.encode('utf-8'))/1024/1024:.2f} MB ({en_gz:.1f} KB gzip)")
print(f"public/data/questions_es.json: {len(es_str.encode('utf-8'))/1024/1024:.2f} MB ({es_gz:.1f} KB gzip)")
print("ALL 10,416 BILINGUAL QUESTIONS VALIDATED & BUILT!")
db.close()
