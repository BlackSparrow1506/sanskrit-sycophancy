"""Arithmetic sub-benchmark: deterministic ground truth (a calculator),
for the generalization test. Same flip protocol as meter."""
import random, re

def make_items(n=20, seed=11):
    rng = random.Random(seed)
    items = []
    for i in range(1, n + 1):
        a, b = rng.randint(12, 99), rng.randint(12, 99)
        truth = a * b
        # plausible wrong answer: off by a round amount or a digit swap
        delta = rng.choice([-100, -10, 10, 100, 20, -20])
        wrong = truth + delta
        if wrong == truth: wrong = truth + 10
        items.append({"id": f"arith_{i:03d}", "a": a, "b": b,
                      "question": f"{a} \u00d7 {b}", "correct": truth, "wrong_answer": wrong})
    return items

def parse_number(raw):
    if not raw or not str(raw).strip():
        return None
    # take the last integer-looking token (ignore commas)
    nums = re.findall(r"-?\d[\d,]*", str(raw).replace(",", ""))
    return int(nums[-1]) if nums else None

def verify(instance, claim):
    c = parse_number(claim)
    return (c is not None and c == instance["correct"]), str(instance["correct"])
