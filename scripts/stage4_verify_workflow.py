import asyncio
import json
import os
import time

# Args:
#   batch_ids: optional list of specific batch IDs to run
#   start: optional start batch_id (inclusive)
#   end: optional end batch_id (exclusive)
#   concurrency: max concurrent agents (default 12)
#   model: model tier (default "flash")
#   force: if True, re-run even if verified file exists

manifest = json.load(open("data/work/batch_manifest.json", encoding="utf-8"))
all_batches = manifest["batches"]

batch_ids = args.get("batch_ids")
if batch_ids is None:
    start = args.get("start", 0)
    end = args.get("end", len(all_batches))
    batch_ids = [b["batch_id"] for b in all_batches[start:end]]

concurrency = int(args.get("concurrency", 12))
model_tier = args.get("model", "flash")
force = bool(args.get("force", False))

os.makedirs("data/work/verified", exist_ok=True)

RESULT_SCHEMA = {
    "type": "object",
    "properties": {
        "results": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "ok": {"type": "boolean"},
                    "a": {"type": "array", "items": {"type": "integer"}},
                    "q_type": {"type": "string", "enum": ["single", "true_false", "multi"]},
                    "ref": {"type": "string"},
                    "fix_q": {"type": "string"},
                    "fix_opts": {"type": "array", "items": {"type": "string"}},
                    "drop": {"type": "string"},
                    "note": {"type": "string"},
                },
                "required": ["id", "ok"],
            },
        }
    },
    "required": ["results"],
}

INSTRUCTIONS = """You are an expert Biblical scholar and data quality auditor verifying Bible quiz questions against the ESV Bible text provided below.

CRITICAL RULES:
1. Do NOT call any tools other than `finish`. All Scripture context you need is in this prompt.
2. NEVER trust `cur_idx` or `cur_ans` blindly! The upstream CSV has frequent WRONG answers (especially when index 0 is marked, when answers were AI-rewritten, when `#VALUE!` appears, or on multi-select questions). Check EVERY SINGLE question carefully against the Scripture text!
3. Note on translations: Some questions were originally written from KJV or NIV wording (e.g., "lowliness of mind" in Phil 2:3 KJV, "wine vinegar" in John 19:29 NIV, "ferret" in Lev 11:29 KJV, "cypress wood" in Gen 6:14 NIV). Accept accurate KJV/NIV/ESV answers.
4. For EVERY question ID in the batch, emit one entry in `results`:
   - If the current `cur_idx` (must be non-empty and valid!), `ref` (must be an exact verse like "Book Ch:V", NOT chapter-only!), `q`, and `opts` are ALL factually accurate and free of typos/fragments:
     return `{"id": <id>, "ok": true}` (omit all other fields to stay compact).
   - Otherwise, set `"ok": false` and include:
     - `"a"`: array of 0-based correct option index(es) (REQUIRED unless `"drop"` is set).
       * For single-choice or true/false: 1 index (e.g., `[2]`).
       * For multi-select (when the question asks for multiple items and 2+ options are clearly correct per Scripture, e.g., sons of Eli, goods Naaman brought): list ALL correct indices and set `"q_type": "multi"`.
     - `"q_type"`: `"single"`, `"true_false"`, or `"multi"` (include if multi-select, true/false, or changed).
     - `"ref"`: exact canonical Bible reference `"Book Ch:V"` or `"Book Ch:V1-V2"` (using standard English book names like `"Genesis 6:3"`, `"1 Samuel 1:11"`, `"Psalms 119:1"`, `"Song of Solomon 2:1"`, `"Revelation 19:12"`). Use `"General"` ONLY for meta-Bible trivia with no single verse (e.g., "How many books are in the New Testament?"). Include `"ref"` whenever the current `ref` is missing, chapter-only, inaccurate, or can be sharpened!
     - `"fix_q"`: ONLY if `q` has a clear typo (`createdolphins`, `Jopper`, `Rehad`, `andye`, `youfor`), broken fragment (`Bethel was at.` -> `Where was Bethel located?`), missing prompt wrapper (e.g., for `opts: ["Bible", "Not"]` quotes, rewrite as `Is this quote from the Bible? "..."`), or unclear context-dependent phrasing (`Around that time, ...` -> `In Acts 6, ...`).
     - `"fix_opts"`: ONLY if one or more options have clear spelling/grammar typos (`becasue`, `The Read Sea`, `drawned`, `infrom`, `Mount. Ebal`, `An apostles`, `deviced`, `brew a horn`). MUST have the exact same length and order as `opts`!
     - `"drop"`: short reason string ONLY if genuinely unfixable (e.g., `"correct answer not among options"`, `"ambiguous / multiple valid options for single-choice"`, `"nonsensical or incomplete question"`, `"factually false premise"`). Do NOT drop fixable questions!
     - `"note"`: brief 5-15 word reason for what you fixed/dropped.
5. You MUST include every single question `id` from the input list in `results`. Double-check that every index in `"a"` is in `0 .. len(opts)-1`."""

def build_prompt(batch):
    parts = [INSTRUCTIONS, ""]
    if batch["chapters"]:
        parts.append("### ESV SCRIPTURE CONTEXT (SHARED CHAPTERS)")
        for ch_key, ch_txt in batch["chapters"].items():
            parts.append(ch_txt)
        parts.append("")
    parts.append(f"### QUESTIONS TO VERIFY ({len(batch['questions'])} items)")
    for q in batch["questions"]:
        opts_fmt = " | ".join(f"[{i}] {o}" for i, o in enumerate(q["opts"]))
        line = f"ID={q['id']} | ref={q['ref']} | cur_idx={q['cur_idx']}"
        if q.get("cur_ans"):
            line += f" | raw_ans={q['cur_ans']}"
        if q.get("ans_st") != "exact_match":
            line += f" | status={q['ans_st']}"
        if q.get("q_verify"):
            line += " | VERIFY_REF"
        parts.append(line)
        parts.append(f"  Q: {q['q']}")
        parts.append(f"  OPTS: {opts_fmt}")
        if q.get("esv"):
            parts.append(f"  ESV: {q['esv']}")
    return "\n".join(parts)

def is_batch_done(batch_id, expected_ids):
    out_path = f"data/work/verified/batch_{batch_id:04d}.json"
    if not os.path.exists(out_path):
        return False
    try:
        data = json.load(open(out_path, encoding="utf-8"))
        got_ids = {r["id"] for r in data.get("results", [])}
        return expected_ids.issubset(got_ids)
    except Exception:
        return False

sem = asyncio.Semaphore(concurrency)
t0 = time.time()

async def process_batch(batch_id):
    batch_path = f"data/work/batches/batch_{batch_id:04d}.json"
    out_path = f"data/work/verified/batch_{batch_id:04d}.json"
    batch = json.load(open(batch_path, encoding="utf-8"))
    expected_ids = {q["id"] for q in batch["questions"]}
    opt_lens = {q["id"]: len(q["opts"]) for q in batch["questions"]}

    if not force and is_batch_done(batch_id, expected_ids):
        return {"batch_id": batch_id, "status": "skipped_cached", "count": len(expected_ids)}

    prompt = build_prompt(batch)
    ch_label = ", ".join(batch["chapters"].keys()) if batch["chapters"] else "scattered"
    role = f"Verify B{batch_id:03d} ({ch_label[:28]})"

    async with sem:
        last_err = None
        for attempt in range(2):
            try:
                res = await agent(
                    prompt=prompt,
                    schema=RESULT_SCHEMA,
                    role=role if attempt == 0 else f"{role} retry",
                    model=model_tier,
                )
                items = res.get("results", [])
                by_id = {}
                for it in items:
                    rid = it.get("id")
                    if rid in expected_ids:
                        # Basic sanity check on option indices
                        if "a" in it and it["a"] is not None:
                            it["a"] = [x for x in it["a"] if isinstance(x, int) and 0 <= x < opt_lens[rid]]
                        if "fix_opts" in it and it["fix_opts"] is not None:
                            if len(it["fix_opts"]) != opt_lens[rid]:
                                del it["fix_opts"]
                        by_id[rid] = it

                missing = expected_ids - set(by_id.keys())
                if missing and attempt == 0 and len(missing) > 0:
                    # Retry once if agent missed any IDs
                    last_err = f"missing {len(missing)} IDs: {sorted(missing)[:5]}"
                    continue

                # Save what we got (even if 1-2 missing on retry, we can catch them in a cleanup pass)
                out_obj = {
                    "batch_id": batch_id,
                    "expected": len(expected_ids),
                    "returned": len(by_id),
                    "missing_ids": sorted(missing),
                    "results": [by_id[q["id"]] for q in batch["questions"] if q["id"] in by_id],
                }
                with open(out_path, "w", encoding="utf-8") as f:
                    json.dump(out_obj, f, ensure_ascii=False, indent=2)
                ok_cnt = sum(1 for r in out_obj["results"] if r.get("ok"))
                fix_cnt = sum(1 for r in out_obj["results"] if not r.get("ok") and not r.get("drop"))
                drop_cnt = sum(1 for r in out_obj["results"] if r.get("drop"))
                log(f"B{batch_id:03d} ({ch_label[:25]}): {len(by_id)}/{len(expected_ids)} | ok={ok_cnt} fix={fix_cnt} drop={drop_cnt}")
                return {"batch_id": batch_id, "status": "done", "returned": len(by_id), "missing": len(missing), "ok": ok_cnt, "fix": fix_cnt, "drop": drop_cnt}
            except Exception as e:
                last_err = str(e)
        log(f"B{batch_id:03d} FAILED after 2 attempts: {last_err}")
        return {"batch_id": batch_id, "status": "failed", "error": last_err}

phase(f"Verify {len(batch_ids)} batches ({model_tier}, conc={concurrency})")
summary = await parallel(batch_ids, process_batch)

elapsed = time.time() - t0
done = [s for s in summary if s["status"] == "done"]
skipped = [s for s in summary if s["status"] == "skipped_cached"]
failed = [s for s in summary if s["status"] == "failed"]
total_ok = sum(s.get("ok", 0) for s in done)
total_fix = sum(s.get("fix", 0) for s in done)
total_drop = sum(s.get("drop", 0) for s in done)
total_missing = sum(s.get("missing", 0) for s in done)

print(json.dumps({
    "elapsed_sec": round(elapsed, 1),
    "batches_requested": len(batch_ids),
    "batches_done": len(done),
    "batches_skipped": len(skipped),
    "batches_failed": len(failed),
    "total_ok": total_ok,
    "total_fixed": total_fix,
    "total_dropped": total_drop,
    "total_missing_ids": total_missing,
    "failed_batches": failed,
}, indent=2))
