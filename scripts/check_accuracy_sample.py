import csv

rows = list(csv.DictReader(open("data/raw/all-questions.csv", encoding="utf-8-sig")))

print("=== JOSHUA 8 (rows 320-340) ===")
for i in range(320, 338):
    r = rows[i]
    print(f"{i}: Q={r['text']}")
    print(f"   A={r['answer']!r} | OPTS={r['options']}")

print("\n=== STRATIFIED SAMPLE ACROSS ALL 10,595 ROWS ===")
for i in [10, 500, 1000, 1500, 2000, 2500, 3000, 3500, 4000, 4500, 5000, 5500, 6000, 6500, 7000, 7500, 8000, 8500, 9000, 9500, 10000, 10500]:
    r = rows[i]
    print(f"{i}: [{r['quote'] or r['ai_quote']}] Q={r['text']}")
    print(f"   A={r['answer']!r} | OPTS={r['options']}")
