import asyncio
import json
import os
import time

SCRATCH_DIR = r"C:\Users\ASUS\.gemini\antigravity-cli\brain\b7827d8a-a0cd-4005-8af8-a6f89cd6063b\scratch\es_work"
BATCHES_DIR = os.path.join(SCRATCH_DIR, "batches")
OUT_DIR = os.path.join(SCRATCH_DIR, "translated")
os.makedirs(OUT_DIR, exist_ok=True)

manifest = json.load(open(os.path.join(SCRATCH_DIR, "manifest.json"), encoding="utf-8"))
all_batches = manifest["batches"]

batch_ids = args.get("batch_ids")
if batch_ids is None:
    start = int(args.get("start", 0))
    end = int(args.get("end", len(all_batches)))
    batch_ids = [b["batch_id"] for b in all_batches[start:end]]

concurrency = int(args.get("concurrency", 16))
model_tier = args.get("model", "flash")
force = bool(args.get("force", False))

SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "q": {"type": "string"},
                    "o": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["id", "q", "o"],
            },
        }
    },
    "required": ["items"],
}

INSTRUCTIONS = """You are an expert Biblical translator translating Bible quiz questions from English into clear, natural, neutral Spanish using Reina-Valera 1960 (RVR1960) biblical terminology.

STRICT RULES:
1. Do NOT call any tools other than `finish`.
2. Translate EVERY item's `q` (question) and `o` (options array) into natural, grammatical Spanish with proper opening/closing question marks (`¿...?`) and accents (`á é í ó ú ñ`).
3. Use standard RVR1960 Spanish biblical names, places, book names, and measures (e.g., Génesis, Éxodo, Josué, Hai, Jericó, Noé, Moisés, Elías, Eliseo, Naamán, Juan el Bautista, Hechos, Apocalipsis, codos, siclos, talentos, fariseos, escribas). Use the provided `RV60` verse text as your primary reference for exact Spanish wording and names!
4. For fill-in-the-blank questions containing `_____`, keep `_____` in the Spanish translation and align the phrasing naturally with the RVR1960 verse so the correct option fits the blank cleanly.
5. For True/False or Yes/No options, translate cleanly as `["Verdadero", "Falso"]` or `["Sí", "No"]` matching the EXACT same order as input.
6. CRITICAL: `o` MUST have the EXACT SAME NUMBER of items in the EXACT SAME ORDER as the input `o`! Never merge, split, drop, or reorder options!
7. Return EVERY `id` from the batch in `items` (do not skip any item)."""

def build_prompt(batch):
    lines = [INSTRUCTIONS, "", f"### TRANSLATE {len(batch['items'])} ITEMS TO SPANISH (RVR1960)"]
    for it in batch["items"]:
        lines.append(f"ID={it['id']} | REF={it['ref']} | N_OPTS={len(it['o'])}")
        lines.append(f"  Q: {it['q']}")
        lines.append(f"  O: {json.dumps(it['o'], ensure_ascii=False)}")
        if it.get("rv"):
            lines.append(f"  RV60: {it['rv']}")
    return "\n".join(lines)

def is_done(batch_id, expected_lens):
    p = os.path.join(OUT_DIR, f"batch_{batch_id:04d}.json")
    if not os.path.exists(p):
        return False
    try:
        d = json.load(open(p, encoding="utf-8"))
        got = {x["id"]: x for x in d.get("items", [])}
        if set(got.keys()) != set(expected_lens.keys()):
            return False
        return all(
            isinstance(got[k].get("q"), str)
            and got[k]["q"].strip()
            and isinstance(got[k].get("o"), list)
            and len(got[k]["o"]) == v
            and all(isinstance(s, str) and s.strip() for s in got[k]["o"])
            for k, v in expected_lens.items()
        )
    except Exception:
        return False

sem = asyncio.Semaphore(concurrency)
t0 = time.time()

async def run_one(batch_id):
    bpath = os.path.join(BATCHES_DIR, f"batch_{batch_id:04d}.json")
    opath = os.path.join(OUT_DIR, f"batch_{batch_id:04d}.json")
    batch = json.load(open(bpath, encoding="utf-8"))
    expected_lens = {it["id"]: len(it["o"]) for it in batch["items"]}

    if not force and is_done(batch_id, expected_lens):
        return {"batch_id": batch_id, "status": "skipped", "count": len(expected_lens)}

    prompt = build_prompt(batch)
    label = f"{batch['items'][0]['ref']}..{batch['items'][-1]['ref']}"
    role = f"ES B{batch_id:03d} ({label[:24]})"

    async with sem:
        last_err = None
        for attempt in range(2):
            try:
                res = await agent(
                    prompt=prompt,
                    schema=SCHEMA,
                    role=role if attempt == 0 else f"{role} retry",
                    model=model_tier,
                )
                by_id = {}
                bad_len = []
                for x in res.get("items", []):
                    rid = x.get("id")
                    if rid in expected_lens:
                        q_s = (x.get("q") or "").strip()
                        o_l = [str(s).strip() for s in (x.get("o") or [])]
                        if q_s and len(o_l) == expected_lens[rid] and all(o_l):
                            by_id[rid] = {"id": rid, "q": q_s, "o": o_l}
                        else:
                            bad_len.append(rid)

                missing = set(expected_lens.keys()) - set(by_id.keys())
                if missing and attempt == 0:
                    last_err = f"missing={len(missing)}, bad_len={len(bad_len)}"
                    continue

                out_obj = {
                    "batch_id": batch_id,
                    "expected": len(expected_lens),
                    "returned": len(by_id),
                    "missing_ids": sorted(missing),
                    "items": [by_id[it["id"]] for it in batch["items"] if it["id"] in by_id],
                }
                with open(opath, "w", encoding="utf-8") as f:
                    json.dump(out_obj, f, ensure_ascii=False, indent=2)
                log(f"ES B{batch_id:03d} ({label[:24]}): {len(by_id)}/{len(expected_lens)}")
                return {"batch_id": batch_id, "status": "done", "returned": len(by_id), "missing": len(missing)}
            except Exception as e:
                last_err = str(e)
        log(f"ES B{batch_id:03d} FAILED: {last_err}")
        return {"batch_id": batch_id, "status": "failed", "error": last_err}

phase(f"Translate {len(batch_ids)} batches to Spanish ({model_tier}, conc={concurrency})")
summary = await parallel(batch_ids, run_one)

elapsed = time.time() - t0
done = [s for s in summary if s["status"] == "done"]
skipped = [s for s in summary if s["status"] == "skipped"]
failed = [s for s in summary if s["status"] == "failed"]
missing_total = sum(s.get("missing", 0) for s in done)

print(json.dumps({
    "elapsed_sec": round(elapsed, 1),
    "requested": len(batch_ids),
    "done": len(done),
    "skipped": len(skipped),
    "failed": len(failed),
    "missing_ids": missing_total,
    "failed_batches": failed,
}, indent=2))
