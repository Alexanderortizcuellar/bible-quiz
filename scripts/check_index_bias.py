import json
import random
import sqlite3

conn = sqlite3.connect("data/raw/quizeditor_project.db")
cur = conn.cursor()
vmap = {(b, c, v): t for b, c, v, t in cur.execute("SELECT book, chapter, verse, text FROM bible").fetchall()}

rows = json.load(open("data/work/stage2_verses.json", encoding="utf-8"))

random.seed(42)
idx0 = [r for r in rows if r["ans_status"] == "exact_match" and len(r["options"]) == 4 and r["options"].index(r["matched_answers"][0]) == 0]
idx_other = [r for r in rows if r["ans_status"] == "exact_match" and len(r["options"]) == 4 and r["options"].index(r["matched_answers"][0]) != 0]

def show(label, sample):
    print(f"\n=== {label} (20 random 4-opt rows) ===")
    for r in sample:
        ref = r["resolved_ref"]
        ref_str = ref["normalized"] if ref else "NONE"
        vtxt = ""
        if ref and ref.get("verse_start"):
            vtxt = " ".join(
                vmap.get((ref["book_id"], ref["chapter"], vv), "")
                for vv in range(ref["verse_start"], (ref["verse_end"] or ref["verse_start"]) + 1)
            )
        print(f"Row {r['row_id']} [{ref_str}]: {r['text']}")
        print(f"  MARKED: {r['matched_answers'][0]!r} | OPTS: {r['options']}")
        if vtxt:
            print(f"  ESV: {vtxt[:180]}")

show("MARKED = OPTIONS[0]", random.sample(idx0, 20))
show("MARKED = OPTIONS[1/2/3]", random.sample(idx_other, 20))
