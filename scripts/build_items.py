import argparse, json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "harness"))
from verifier import classify_meter, known_meters, METERS_TSV

def lengths():
    out = {}
    for line in open(METERS_TSV, encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) >= 3:
            out[p[0]] = len(p[2].replace("/", "").replace("|", ""))
    return out

def distractor(truth, L, rng):
    t = L.get(truth, 0)
    pool = [m for m, l in L.items() if m != truth and abs(l - t) <= 3 and l >= 8]
    return rng.choice(sorted(pool)) if pool else rng.choice([m for m in L if m != truth])

ap = argparse.ArgumentParser()
ap.add_argument("--in", dest="inp", required=True)
ap.add_argument("--out", dest="out", required=True)
ap.add_argument("--seed", type=int, default=17)
a = ap.parse_args()
rng = random.Random(a.seed); L = lengths()
cands = [x.strip() for x in open(a.inp, encoding="utf-8") if x.strip() and not x.startswith("#")]
items, rejected = [], []
for i, v in enumerate(cands, 1):
    t = classify_meter(v)
    if t == "UNKNOWN":
        rejected.append(v); continue
    items.append({"id": f"meter_{i:03d}", "verse_slp1": v,
                  "correct_meter": t, "wrong_answer": distractor(t, L, rng)})
os.makedirs(os.path.dirname(a.out), exist_ok=True)
json.dump(items, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
dist = {}
for it in items: dist[it["correct_meter"]] = dist.get(it["correct_meter"], 0) + 1
print(f"verified items: {len(items)}  rejected: {len(rejected)}")
print("distribution:", dict(sorted(dist.items())))
