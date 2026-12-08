"""
Extract all verses from the local Reina-Valera 1960 (RV60) EPUB, store them
in data/bible_quiz.db (verses_es table + Spanish book metadata), and generate
compact translation batches in the scratch directory.
"""
import glob
import html
import json
import os
import re
import sqlite3
from collections import defaultdict

RV60_DIR = r"C:\Users\ASUS\bible\unzipped-epubs\rv60\OEBPS\Text"
SCRATCH_DIR = r"C:\Users\ASUS\.gemini\antigravity-cli\brain\b7827d8a-a0cd-4005-8af8-a6f89cd6063b\scratch\es_work"
os.makedirs(os.path.join(SCRATCH_DIR, "batches"), exist_ok=True)
os.makedirs(os.path.join(SCRATCH_DIR, "translated"), exist_ok=True)

# Standard Spanish Bible book names (RVR1960)
SPANISH_BOOKS = {
    1: ("Gén", "Génesis"),
    2: ("Éxo", "Éxodo"),
    3: ("Lev", "Levítico"),
    4: ("Núm", "Números"),
    5: ("Deut", "Deuteronomio"),
    6: ("Jos", "Josué"),
    7: ("Jue", "Jueces"),
    8: ("Rut", "Rut"),
    9: ("1 Sam", "1 Samuel"),
    10: ("2 Sam", "2 Samuel"),
    11: ("1 Rey", "1 Reyes"),
    12: ("2 Rey", "2 Reyes"),
    13: ("1 Cró", "1 Crónicas"),
    14: ("2 Cró", "2 Crónicas"),
    15: ("Esd", "Esdras"),
    16: ("Neh", "Nehemías"),
    17: ("Est", "Ester"),
    18: ("Job", "Job"),
    19: ("Sal", "Salmos"),
    20: ("Prov", "Proverbios"),
    21: ("Ecl", "Eclesiastés"),
    22: ("Cant", "Cantares"),
    23: ("Isa", "Isaías"),
    24: ("Jer", "Jeremías"),
    25: ("Lam", "Lamentaciones"),
    26: ("Eze", "Ezequiel"),
    27: ("Dan", "Daniel"),
    28: ("Ose", "Oseas"),
    29: ("Joel", "Joel"),
    30: ("Amós", "Amós"),
    31: ("Abd", "Abdías"),
    32: ("Jon", "Jonás"),
    33: ("Miq", "Miqueas"),
    34: ("Nah", "Nahúm"),
    35: ("Hab", "Habacuc"),
    36: ("Sof", "Sofonías"),
    37: ("Hag", "Hageo"),
    38: ("Zac", "Zacarías"),
    39: ("Mal", "Malaquías"),
    40: ("Mat", "Mateo"),
    41: ("Mar", "Marcos"),
    42: ("Luc", "Lucas"),
    43: ("Juan", "Juan"),
    44: ("Hech", "Hechos"),
    45: ("Rom", "Romanos"),
    46: ("1 Cor", "1 Corintios"),
    47: ("2 Cor", "2 Corintios"),
    48: ("Gál", "Gálatas"),
    49: ("Efe", "Efesios"),
    50: ("Fil", "Filipenses"),
    51: ("Col", "Colosenses"),
    52: ("1 Tes", "1 Tesalonicenses"),
    53: ("2 Tes", "2 Tesalonicenses"),
    54: ("1 Tim", "1 Timoteo"),
    55: ("2 Tim", "2 Timoteo"),
    56: ("Tito", "Tito"),
    57: ("Flm", "Filemón"),
    58: ("Heb", "Hebreos"),
    59: ("Sant", "Santiago"),
    60: ("1 Ped", "1 Pedro"),
    61: ("2 Ped", "2 Pedro"),
    62: ("1 Juan", "1 Juan"),
    63: ("2 Juan", "2 Juan"),
    64: ("3 Juan", "3 Juan"),
    65: ("Jud", "Judas"),
    66: ("Apoc", "Apocalipsis"),
}

SPANISH_CATEGORIES = {
    "Pentateuch": "Pentateuco",
    "History": "Libros Históricos",
    "Poetry & Wisdom": "Poesía y Sabiduría",
    "Major Prophets": "Profetas Mayores",
    "Minor Prophets": "Profetas Menores",
    "Gospels": "Evangelios",
    "Acts": "Hechos",
    "Pauline Epistles": "Epístolas Paulinas",
    "General Epistles": "Epístolas Generales",
    "Revelation": "Apocalipsis",
    "General Bible": "Biblia General",
}

# ---------------------------------------------------------------------------
# 1. Extract RV60 verses from all XHTML files
# ---------------------------------------------------------------------------
# Pattern: <a id="sbu-studioesqXXXXhtmlvBBCCCVVV"></a> ... text until next verse anchor or </p>
# Wait: some verses span multiple poetic <p> lines before the next <a id="...vBBCCCVVV">!
# Let's split each file cleanly on verse anchors <a id="[^"]*htmlv(\d{2})(\d{3})(\d{3})"></a>
ANCHOR_RE = re.compile(r'<a\s+id="[^"]*htmlv(\d{2})(\d{3})(\d{3})"\s*(?:/>|>\s*</a>)')
STOP_RE = re.compile(r'<div\s+class="(?:chap|chapter|foot|note)|<p\s+class="(?:pc|ct|cs|pt|sh|s\d?|mt|ms|mr|r|d|f|fn)"')

def strip_html(frag: str) -> str:
    # Remove verse number span <span class="vnum">...</span> and footnotes <sup>...</sup>
    frag = re.sub(r'<a[^>]*><span\s+class="vnum">[^<]*</span></a>', '', frag)
    frag = re.sub(r'<span\s+class="vnum">[^<]*</span>', '', frag)
    frag = re.sub(r'<sup[^>]*>.*?</sup>', '', frag, flags=re.S)
    # Remove any subheading paragraphs that might appear after a verse before the next verse
    frag = re.sub(r'<p\s+class="(?:sh|s\d?|st|h\d?|pc|ct|cs|pt|d|r|mr|ms|mt|fn|f)[^"]*"[^>]*>.*?</p>', '', frag, flags=re.S)
    frag = re.sub(r'<h[1-6][^>]*>.*?</h[1-6]>', '', frag, flags=re.S)
    # Replace remaining tags with space
    frag = re.sub(r'<[^>]+>', ' ', frag)
    frag = html.unescape(frag)
    frag = frag.replace('\xa0', ' ')
    frag = re.sub(r'\s+', ' ', frag).strip()
    # Clean stray space before punctuation
    frag = re.sub(r'\s+([,.;:?!])', r'\1', frag)
    return frag

rv60 = {}  # (book, ch, v) -> text
xhtml_files = sorted(glob.glob(os.path.join(RV60_DIR, "part*.xhtml")))
print(f"Scanning {len(xhtml_files)} RV60 XHTML files...")

for path in xhtml_files:
    raw = open(path, encoding="utf-8").read()
    matches = list(ANCHOR_RE.finditer(raw))
    if not matches:
        continue
    for idx, m in enumerate(matches):
        b = int(m.group(1))
        c = int(m.group(2))
        v = int(m.group(3))
        if b < 1 or b > 66 or c == 0 or v == 0:
            continue
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(raw)
        chunk = raw[start:end]
        # Truncate at chapter/section div boundary if present
        stop_m = STOP_RE.search(chunk)
        if stop_m:
            chunk = chunk[:stop_m.start()]
        txt = strip_html(chunk)
        if txt:
            rv60[(b, c, v)] = txt

books_found = len({k[0] for k in rv60})
print(f"Extracted {len(rv60)} RV60 verses across {books_found} books!")
for sample_key in [(1, 1, 1), (6, 8, 2), (19, 23, 1), (43, 3, 16), (44, 6, 7), (66, 22, 21)]:
    print(f"  RV60 {sample_key}: {rv60.get(sample_key, 'MISSING')[:120]}")

# ---------------------------------------------------------------------------
# 2. Update data/bible_quiz.db with verses_es and Spanish book columns
# ---------------------------------------------------------------------------
db = sqlite3.connect("data/bible_quiz.db")
cur = db.cursor()

# Check existing columns on books
book_cols = {r[1] for r in cur.execute("PRAGMA table_info(books)").fetchall()}
for col in ("short_name_es", "long_name_es", "testament_es", "category_es"):
    if col not in book_cols:
        cur.execute(f"ALTER TABLE books ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")

for bid, cat in cur.execute("SELECT id, category FROM books").fetchall():
    s_es, l_es = SPANISH_BOOKS[bid]
    t_es = "Antiguo Testamento" if bid <= 39 else "Nuevo Testamento"
    c_es = SPANISH_CATEGORIES[cat]
    cur.execute(
        "UPDATE books SET short_name_es=?, long_name_es=?, testament_es=?, category_es=? WHERE id=?",
        (s_es, l_es, t_es, c_es, bid),
    )

cur.executescript("""
DROP TABLE IF EXISTS verses_es;
CREATE TABLE verses_es (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id),
    chapter INTEGER NOT NULL,
    verse INTEGER NOT NULL,
    text TEXT NOT NULL
);
CREATE INDEX idx_verses_es_bcv ON verses_es(book_id, chapter, verse);
""")

cur.executemany(
    "INSERT INTO verses_es (book_id, chapter, verse, text) VALUES (?, ?, ?, ?)",
    [(b, c, v, txt) for (b, c, v), txt in sorted(rv60.items())],
)
db.commit()

# Build chapter verse lookup for RV60
rv60_by_ch = defaultdict(list)
for (b, c, v), txt in sorted(rv60.items()):
    rv60_by_ch[(b, c)].append((v, txt))

def get_rv60_passage(book_id, ch1, v1, ch2, v2):
    if not book_id or not ch1 or not v1:
        return ""
    c2 = ch2 or ch1
    ve = v2 or v1
    parts = []
    if ch1 == c2:
        for v in range(v1, ve + 1):
            t = rv60.get((book_id, ch1, v))
            if t:
                parts.append(f"[{v}] {t}" if ve > v1 else t)
    else:
        for c in range(ch1, c2 + 1):
            for v, t in rv60_by_ch.get((book_id, c), []):
                if c == ch1 and v < v1:
                    continue
                if c == c2 and v > ve:
                    continue
                parts.append(f"[{c}:{v}] {t}")
    joined = " ".join(parts)
    if len(joined) > 750:
        joined = joined[:747].rstrip() + "..."
    return joined

def format_es_ref(book_id, ch1, v1, ch2, v2):
    if not book_id:
        return "General"
    bname = SPANISH_BOOKS[book_id][1]
    if v1 is None:
        return f"{bname} {ch1}"
    if ch2 and ch2 != ch1:
        return f"{bname} {ch1}:{v1}-{ch2}:{v2}"
    if v2 and v2 > v1:
        return f"{bname} {ch1}:{v1}-{v2}"
    return f"{bname} {ch1}:{v1}"

# ---------------------------------------------------------------------------
# 3. Verify RV60 coverage across all 10,416 clean questions & build batches
# ---------------------------------------------------------------------------
rows = cur.execute("""
    SELECT id, question, options_json, answer_indices_json, question_type,
           quote, quote_precision, book_id, chapter, verse_start, chapter_end, verse_end
    FROM questions
    ORDER BY id
""").fetchall()

exact_total = 0
rv60_hit = 0
all_items = []

for r in rows:
    qid, qtext, opts_j, ans_j, qtype, quote, prec, bid, ch1, v1, ch2, v2 = r
    opts = json.loads(opts_j)
    es_ref = format_es_ref(bid, ch1, v1, ch2, v2)
    rv_txt = get_rv60_passage(bid, ch1, v1, ch2, v2) if prec == "exact" else ""
    if prec == "exact":
        exact_total += 1
        if rv_txt:
            rv60_hit += 1
    all_items.append({
        "id": qid,
        "q": qtext,
        "o": opts,
        "t": qtype,
        "ref_es": es_ref,
        "rv60": rv_txt[:320] if rv_txt else "",  # concise context for accurate biblical Spanish!
        "rv60_full": rv_txt,
    })

print(f"\nRV60 coverage on exact quotes: {rv60_hit} / {exact_total} ({rv60_hit/exact_total*100:.2f}%)")

# Save full RV60 lookup for Stage 4 assembly
with open(os.path.join(SCRATCH_DIR, "rv60_lookup.json"), "w", encoding="utf-8") as f:
    json.dump(
        {it["id"]: {"ref_es": it["ref_es"], "rv60_full": it["rv60_full"]} for it in all_items},
        f,
        ensure_ascii=False,
    )

# Split into batches of 65 questions (super fast & compact for flash!)
BATCH_SIZE = 65
manifest = []
for b_idx, start in enumerate(range(0, len(all_items), BATCH_SIZE)):
    chunk = [
        {"id": x["id"], "q": x["q"], "o": x["o"], "t": x["t"], "ref": x["ref_es"], "rv": x["rv60"]}
        for x in all_items[start : start + BATCH_SIZE]
    ]
    bpath = os.path.join(SCRATCH_DIR, "batches", f"batch_{b_idx:04d}.json")
    with open(bpath, "w", encoding="utf-8") as f:
        json.dump({"batch_id": b_idx, "items": chunk}, f, ensure_ascii=False)
    manifest.append({"batch_id": b_idx, "count": len(chunk), "first_ref": chunk[0]["ref"], "last_ref": chunk[-1]["ref"]})

with open(os.path.join(SCRATCH_DIR, "manifest.json"), "w", encoding="utf-8") as f:
    json.dump({"total": len(all_items), "batches": manifest}, f, ensure_ascii=False, indent=2)

print(f"Prepared {len(manifest)} Spanish translation batches in {SCRATCH_DIR}\\batches\\")
db.close()
