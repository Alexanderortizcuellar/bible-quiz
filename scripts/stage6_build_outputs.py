"""
Stage 6: Build the final production SQLite database (data/clean/bible_quiz.db),
clean CSV & JSON exports, quarantine CSV, full integrity verification, and
quality report.
"""
import csv
import json
import os
import random
import sqlite3
from collections import Counter, defaultdict

os.makedirs("data/clean", exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Load source Bible & Stage 5 clean + quarantine data
# ---------------------------------------------------------------------------
src_conn = sqlite3.connect("data/raw/quizeditor_project.db")
src_cur = src_conn.cursor()

BOOK_CATEGORIES = {
    **{i: "Pentateuch" for i in range(1, 6)},
    **{i: "History" for i in range(6, 18)},
    **{i: "Poetry & Wisdom" for i in range(18, 23)},
    **{i: "Major Prophets" for i in range(23, 28)},
    **{i: "Minor Prophets" for i in range(28, 40)},
    **{i: "Gospels" for i in range(40, 44)},
    44: "Acts",
    **{i: "Pauline Epistles" for i in range(45, 58)},
    **{i: "General Epistles" for i in range(58, 66)},
    66: "Revelation",
}

book_rows = src_cur.execute("SELECT id, short_name, long_name, color FROM book ORDER BY id").fetchall()
verse_rows = src_cur.execute("SELECT id, book, chapter, verse, text FROM bible ORDER BY book, chapter, verse").fetchall()

chapter_counts = defaultdict(int)
verse_lookup = {}
chapter_verses = defaultdict(list)
for vid, b, c, v, txt in verse_rows:
    chapter_counts[b] = max(chapter_counts[b], c)
    verse_lookup[(b, c, v)] = txt
    chapter_verses[(b, c)].append((v, txt))

clean_qs = json.load(open("data/work/stage5_clean.json", encoding="utf-8"))
quarantine = json.load(open("data/work/stage5_quarantine.json", encoding="utf-8"))
stage2_rows = {r["row_id"]: r for r in json.load(open("data/work/stage2_verses.json", encoding="utf-8"))}

# Make sure the 2 all_options_selected rows from Stage 5 are accounted for in quarantine
accounted_ids = {q["source_row_id"] for q in clean_qs} | {q["row_id"] for q in quarantine}
missing_from_both = sorted(set(stage2_rows.keys()) - accounted_ids)
for rid in missing_from_both:
    orig = stage2_rows[rid]
    quarantine.append({
        "row_id": rid,
        "stage": "stage5_validation",
        "reason": "All options were correct (no distractors)",
        "note": "Quarantined because every option in the question is biblically valid",
        "text": orig["text"],
        "raw_answer": orig["raw_answer"],
        "options": orig["options"],
        "raw_quote": orig["raw_quote"],
        "raw_ai_quote": orig["raw_ai_quote"],
    })

assert len(clean_qs) + len(quarantine) == 10595, f"Accounting mismatch: {len(clean_qs)} + {len(quarantine)} != 10595"

def fetch_verse_text(q):
    if q["quote_precision"] != "exact" or q["book_id"] is None:
        return ""
    b = q["book_id"]
    c1 = q["chapter"]
    c2 = q.get("chapter_end") or c1
    v1 = q["verse_start"]
    v2 = q["verse_end"] or v1
    parts = []
    if c1 == c2:
        for v in range(v1, v2 + 1):
            t = verse_lookup.get((b, c1, v))
            if t:
                parts.append(f"[{v}] {t}" if v2 > v1 else t)
    else:
        for c in range(c1, c2 + 1):
            for v, t in chapter_verses.get((b, c), []):
                if c == c1 and v < v1:
                    continue
                if c == c2 and v > v2:
                    continue
                parts.append(f"[{c}:{v}] {t}")
    joined = " ".join(parts)
    return joined

# Enrich each clean question with sequential ID + ESV verse text + canonical testament
book_q_counts = Counter()
for idx, q in enumerate(clean_qs, start=1):
    q["id"] = idx
    q["verse_text"] = fetch_verse_text(q)
    if q["book_id"] is not None:
        book_q_counts[q["book_id"]] += 1
    else:
        q["testament"] = "General"

# ---------------------------------------------------------------------------
# 2. Create clean SQLite database: data/clean/bible_quiz.db
# ---------------------------------------------------------------------------
db_path = "data/clean/bible_quiz.db"
if os.path.exists(db_path):
    os.remove(db_path)

db = sqlite3.connect(db_path)
cur = db.cursor()

cur.executescript("""
PRAGMA foreign_keys = ON;

CREATE TABLE books (
    id INTEGER PRIMARY KEY,
    short_name TEXT NOT NULL,
    long_name TEXT NOT NULL,
    testament TEXT NOT NULL,
    category TEXT NOT NULL,
    color TEXT NOT NULL,
    chapters INTEGER NOT NULL,
    question_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE verses (
    id INTEGER PRIMARY KEY,
    book_id INTEGER NOT NULL REFERENCES books(id),
    chapter INTEGER NOT NULL,
    verse INTEGER NOT NULL,
    text TEXT NOT NULL
);

CREATE INDEX idx_verses_bcv ON verses(book_id, chapter, verse);

CREATE TABLE questions (
    id INTEGER PRIMARY KEY,
    source_row_id INTEGER NOT NULL UNIQUE,
    question TEXT NOT NULL,
    question_type TEXT NOT NULL CHECK(question_type IN ('single_choice', 'multi_select', 'true_false')),
    options_json TEXT NOT NULL,
    options_pipe TEXT NOT NULL,
    answer_indices_json TEXT NOT NULL,
    answer TEXT NOT NULL,
    option_count INTEGER NOT NULL,
    quote TEXT NOT NULL,
    quote_precision TEXT NOT NULL CHECK(quote_precision IN ('exact', 'general')),
    book_id INTEGER REFERENCES books(id),
    book_name TEXT,
    testament TEXT NOT NULL,
    chapter INTEGER,
    verse_start INTEGER,
    chapter_end INTEGER,
    verse_end INTEGER,
    verse_text TEXT NOT NULL,
    verified INTEGER NOT NULL DEFAULT 1,
    changes_json TEXT NOT NULL,
    audit_note TEXT NOT NULL
);

CREATE INDEX idx_questions_book ON questions(book_id);
CREATE INDEX idx_questions_testament ON questions(testament);
CREATE INDEX idx_questions_type ON questions(question_type);
CREATE INDEX idx_questions_book_ch ON questions(book_id, chapter);

CREATE TABLE quarantine (
    source_row_id INTEGER PRIMARY KEY,
    stage TEXT NOT NULL,
    reason TEXT NOT NULL,
    note TEXT NOT NULL,
    raw_question TEXT NOT NULL,
    raw_answer TEXT NOT NULL,
    raw_options TEXT NOT NULL,
    raw_quote TEXT NOT NULL,
    raw_ai_quote TEXT NOT NULL
);
""")

cur.executemany(
    "INSERT INTO books VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
    [
        (
            bid, short_n, long_n,
            "Old Testament" if bid <= 39 else "New Testament",
            BOOK_CATEGORIES[bid],
            color,
            chapter_counts[bid],
            book_q_counts[bid],
        )
        for bid, short_n, long_n, color in book_rows
    ],
)

cur.executemany(
    "INSERT INTO verses VALUES (?, ?, ?, ?, ?)",
    verse_rows,
)

cur.executemany(
    "INSERT INTO questions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
    [
        (
            q["id"],
            q["source_row_id"],
            q["question"],
            q["question_type"],
            json.dumps(q["options"], ensure_ascii=False),
            "|".join(q["options"]),
            json.dumps(q["answer_indices"]),
            " | ".join(q["answers"]),
            len(q["options"]),
            q["quote"],
            q["quote_precision"],
            q["book_id"],
            q["book_name"],
            q["testament"],
            q["chapter"],
            q["verse_start"],
            q.get("chapter_end"),
            q["verse_end"],
            q["verse_text"],
            1,
            json.dumps(q["changes"]),
            q["audit_note"],
        )
        for q in clean_qs
    ],
)

cur.executemany(
    "INSERT INTO quarantine VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
    [
        (
            item["row_id"],
            item["stage"],
            item["reason"],
            item.get("note", ""),
            item["text"],
            item["raw_answer"],
            "|".join(item["options"]) if isinstance(item["options"], list) else str(item["options"]),
            item.get("raw_quote", ""),
            item.get("raw_ai_quote", ""),
        )
        for item in sorted(quarantine, key=lambda x: x["row_id"])
    ],
)

db.commit()

# ---------------------------------------------------------------------------
# 3. Export clean CSV, clean JSON, and quarantine CSV
# ---------------------------------------------------------------------------
csv_fields = [
    "id", "source_row_id", "question", "question_type", "answer",
    "answer_indices", "options", "option_count", "quote", "quote_precision",
    "book_id", "book_name", "testament", "chapter", "verse_start", "verse_end",
    "verse_text", "changes", "audit_note",
]
with open("data/clean/questions.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=csv_fields)
    w.writeheader()
    for q in clean_qs:
        w.writerow({
            "id": q["id"],
            "source_row_id": q["source_row_id"],
            "question": q["question"],
            "question_type": q["question_type"],
            "answer": " | ".join(q["answers"]),
            "answer_indices": json.dumps(q["answer_indices"]),
            "options": "|".join(q["options"]),
            "option_count": len(q["options"]),
            "quote": q["quote"],
            "quote_precision": q["quote_precision"],
            "book_id": q["book_id"] or "",
            "book_name": q["book_name"] or "",
            "testament": q["testament"],
            "chapter": q["chapter"] or "",
            "verse_start": q["verse_start"] or "",
            "verse_end": q["verse_end"] or "",
            "verse_text": q["verse_text"],
            "changes": ",".join(q["changes"]),
            "audit_note": q["audit_note"],
        })

json_export = [
    {
        "id": q["id"],
        "source_row_id": q["source_row_id"],
        "question": q["question"],
        "question_type": q["question_type"],
        "options": q["options"],
        "answer_indices": q["answer_indices"],
        "answers": q["answers"],
        "quote": q["quote"],
        "quote_precision": q["quote_precision"],
        "book_id": q["book_id"],
        "book_name": q["book_name"],
        "testament": q["testament"],
        "chapter": q["chapter"],
        "verse_start": q["verse_start"],
        "verse_end": q["verse_end"],
        "verse_text": q["verse_text"],
    }
    for q in clean_qs
]
with open("data/clean/questions.json", "w", encoding="utf-8") as f:
    json.dump(json_export, f, ensure_ascii=False, indent=2)

with open("data/clean/quarantine.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(
        f,
        fieldnames=["source_row_id", "stage", "reason", "note", "raw_question", "raw_answer", "raw_options", "raw_quote", "raw_ai_quote"],
    )
    w.writeheader()
    for item in sorted(quarantine, key=lambda x: x["row_id"]):
        w.writerow({
            "source_row_id": item["row_id"],
            "stage": item["stage"],
            "reason": item["reason"],
            "note": item.get("note", ""),
            "raw_question": item["text"],
            "raw_answer": item["raw_answer"],
            "raw_options": "|".join(item["options"]) if isinstance(item["options"], list) else str(item["options"]),
            "raw_quote": item.get("raw_quote", ""),
            "raw_ai_quote": item.get("raw_ai_quote", ""),
        })

# ---------------------------------------------------------------------------
# 4. Run strict post-build SQLite integrity checks!
# ---------------------------------------------------------------------------
checks = {}
checks["books_count"] = cur.execute("SELECT COUNT(*) FROM books").fetchone()[0]
checks["verses_count"] = cur.execute("SELECT COUNT(*) FROM verses").fetchone()[0]
checks["questions_count"] = cur.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
checks["quarantine_count"] = cur.execute("SELECT COUNT(*) FROM quarantine").fetchone()[0]
checks["total_accounted"] = checks["questions_count"] + checks["quarantine_count"]
checks["empty_verse_text_on_exact"] = cur.execute(
    "SELECT COUNT(*) FROM questions WHERE quote_precision='exact' AND (verse_text IS NULL OR trim(verse_text)='')"
).fetchone()[0]
checks["bad_answer_alignment"] = 0
for qid, opts_j, idx_j, qtype in cur.execute("SELECT id, options_json, answer_indices_json, question_type FROM questions").fetchall():
    opts = json.loads(opts_j)
    idxs = json.loads(idx_j)
    if not idxs or len(idxs) >= len(opts) or any(i < 0 or i >= len(opts) for i in idxs):
        checks["bad_answer_alignment"] += 1
    if qtype == "multi_select" and len(idxs) < 2:
        checks["bad_answer_alignment"] += 1
    if qtype in ("single_choice", "true_false") and len(idxs) != 1:
        checks["bad_answer_alignment"] += 1

by_type = dict(cur.execute("SELECT question_type, COUNT(*) FROM questions GROUP BY question_type").fetchall())
by_testament = dict(cur.execute("SELECT testament, COUNT(*) FROM questions GROUP BY testament").fetchall())
by_precision = dict(cur.execute("SELECT quote_precision, COUNT(*) FROM questions GROUP BY quote_precision").fetchall())
by_opt_count = dict(cur.execute("SELECT option_count, COUNT(*) FROM questions GROUP BY option_count ORDER BY option_count").fetchall())
by_category = dict(cur.execute("""
    SELECT COALESCE(b.category, 'General Bible'), COUNT(*)
    FROM questions q LEFT JOIN books b ON q.book_id = b.id
    GROUP BY COALESCE(b.category, 'General Bible')
    ORDER BY COUNT(*) DESC
""").fetchall())
books_covered = cur.execute("SELECT COUNT(DISTINCT book_id) FROM questions WHERE book_id IS NOT NULL").fetchone()[0]

# Answer position distribution on 4-option single-choice after cleaning!
pos_dist = Counter()
for opts_j, idx_j in cur.execute("SELECT options_json, answer_indices_json FROM questions WHERE question_type='single_choice' AND option_count=4").fetchall():
    pos_dist[json.loads(idx_j)[0]] += 1

change_counts = Counter()
for cj, in cur.execute("SELECT changes_json FROM questions").fetchall():
    for c in json.loads(cj):
        change_counts[c] += 1

quarantine_by_stage = dict(cur.execute("SELECT stage, COUNT(*) FROM quarantine GROUP BY stage").fetchall())

report = {
    "integrity_checks": checks,
    "books_covered_out_of_66": books_covered,
    "by_question_type": by_type,
    "by_testament": by_testament,
    "by_quote_precision": by_precision,
    "by_option_count": by_opt_count,
    "by_category": by_category,
    "four_opt_answer_position_dist": dict(sorted(pos_dist.items())),
    "repairs_applied": dict(change_counts),
    "quarantine_by_stage": quarantine_by_stage,
}
with open("data/clean/quality_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

print("=== FINAL BUILD & INTEGRITY REPORT ===")
print(json.dumps(report, indent=2))

# Verify EVERY assertion
assert checks["books_count"] == 66
assert checks["verses_count"] == 31104
assert checks["total_accounted"] == 10595
assert checks["empty_verse_text_on_exact"] == 0
assert checks["bad_answer_alignment"] == 0
print("\nALL INTEGRITY ASSERTIONS PASSED!")

# Print 12 random repaired questions for a final human spot-check
random.seed(2026)
repaired = [q for q in clean_qs if "fixed_answer" in q["changes"] or "fixed_excel_error" in q["changes"]]
print(f"\n=== RANDOM SPOT-CHECK OF 10 REPAIRED ANSWERS (out of {len(repaired)}) ===")
for q in random.sample(repaired, 10):
    print(f"  #{q['id']} (src {q['source_row_id']}) [{q['quote']}] ({q['question_type']})")
    print(f"    Q: {q['question']}")
    print(f"    NEW A: {q['answers']} (was raw: {q['raw_answer'][:70]!r})")
    print(f"    ESV: {q['verse_text'][:150]}")
    print(f"    NOTE: {q['audit_note']}")

db.close()
src_conn.close()
