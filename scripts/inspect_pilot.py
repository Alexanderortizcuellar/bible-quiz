import json

for bid in [53, 141, 260]:
    b = json.load(open(f"data/work/batches/batch_{bid:04d}.json", encoding="utf-8"))
    v = json.load(open(f"data/work/verified/batch_{bid:04d}.json", encoding="utf-8"))
    qmap = {q["id"]: q for q in b["questions"]}
    print(f"\n================ BATCH {bid} ================")
    shown = 0
    for r in v["results"]:
        q = qmap[r["id"]]
        if not r["ok"]:
            if shown < 18 or r["id"] in (321, 322, 323, 328, 336, 343, 53, 54, 56):
                print(f"  ID {r['id']}: cur={q['cur_idx']} -> new_a={r.get('a')} | q_type={r.get('q_type')} | ref={q['ref']} -> {r.get('ref')} | drop={r.get('drop')}")
                print(f"     Q: {q['q']}")
                print(f"     OPTS: {q['opts']}")
                if r.get("fix_q"):
                    print(f"     FIX_Q: {r['fix_q']}")
                if r.get("fix_opts"):
                    print(f"     FIX_OPTS: {r['fix_opts']}")
                print(f"     NOTE: {r.get('note')}")
                shown += 1
