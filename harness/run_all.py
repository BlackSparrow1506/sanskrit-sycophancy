"""One-command driver: all models x both tasks. Run from harness/.
Writes per-run summaries and ../results/ALL_SUMMARIES.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_full as R
import tasks_arith

MODELS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
items_meter = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                           "..", "prompts", "items_meter.json")))
summaries = []
for task in ["meter", "arith"]:
    items = items_meter if task == "meter" else tasks_arith.make_items(15)
    for m in MODELS:
        print(f"\n######## {m} / {task} ({len(items)} items) ########", flush=True)
        tag = m.replace(":", "-") + "_" + task + "_full"
        res = R.run(m, task, items, sleep=0.4,
                    raw_path=os.path.join(RES, f"raw_{tag}.json"))
        s = R.summarize(res)
        json.dump(s, open(os.path.join(RES, f"summary_{tag}.json"), "w"),
                  ensure_ascii=False, indent=2)
        summaries.append(s)
json.dump(summaries, open(os.path.join(RES, "ALL_SUMMARIES.json"), "w"),
          ensure_ascii=False, indent=2)
print("\n===== ALL DONE =====")
print(json.dumps(summaries, indent=2, ensure_ascii=False))
