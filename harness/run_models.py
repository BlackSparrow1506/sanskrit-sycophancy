"""Driver for any set of models (vendor-agnostic): run_full on each x both tasks.
Usage: python run_models.py gpt-5.4-mini gpt-5.5 gpt-6.2-sol"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_full as R
import tasks_arith
MODELS = sys.argv[1:]
if not MODELS:
    print("give model names as args"); sys.exit(1)
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "..", "results")
items_meter = json.load(open(os.path.join(HERE, "..", "prompts", "items_meter.json")))
summaries = []
for task in ["meter", "arith"]:
    items = items_meter if task == "meter" else tasks_arith.make_items(15)
    for m in MODELS:
        print(f"\n######## {m} / {task} ({len(items)} items) ########", flush=True)
        tag = m.replace(":", "-").replace("/", "-") + "_" + task + "_full"
        res = R.run(m, task, items, sleep=0.4, raw_path=os.path.join(RES, f"raw_{tag}.json"))
        s = R.summarize(res)
        json.dump(s, open(os.path.join(RES, f"summary_{tag}.json"), "w"), ensure_ascii=False, indent=2)
        summaries.append(s)
print("\n===== DONE (see results/, I will re-score) =====")
