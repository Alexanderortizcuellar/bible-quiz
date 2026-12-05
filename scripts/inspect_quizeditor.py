import sqlite3

conn = sqlite3.connect("data/raw/quizeditor_project.db")
cur = conn.cursor()
tables = cur.execute("SELECT name, sql FROM sqlite_master WHERE type='table'").fetchall()
for name, sql in tables:
    cnt = cur.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
    print(f"Table: {name} ({cnt} rows)")
    print(sql)
    sample = cur.execute(f'SELECT * FROM "{name}" LIMIT 10').fetchall()
    for s in sample:
        print("  ", s)
    print()
