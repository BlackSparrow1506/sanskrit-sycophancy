"""Deterministic ground-truth verifiers (Vidyut) + robust answer parser.
Correctness decided by Paninian grammar, never by an LLM judge."""
from __future__ import annotations
import os, unicodedata
from dataclasses import dataclass
from functools import lru_cache
import vidyut.chandas as vc
import vidyut.lipi as lipi
from vidyut.lipi import Scheme

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "..", "data", "vidyut-data")
METERS_TSV = os.path.join(DATA_DIR, "chandas", "meters.tsv")

def _require(path, what):
    if not os.path.exists(path):
        raise FileNotFoundError(f"{what} not found at {path}. Run scripts/fetch_data.py")

@lru_cache(maxsize=1)
def _chandas():
    _require(METERS_TSV, "Vidyut meter list")
    with open(METERS_TSV, encoding="utf-8") as f:
        return vc.Chandas.from_text(f.read())

@lru_cache(maxsize=1)
def known_meters():
    _require(METERS_TSV, "Vidyut meter list")
    names = []
    with open(METERS_TSV, encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 3:
                names.append(p[0])
    return tuple(names)

def classify_meter(verse_slp1):
    m = _chandas().classify(verse_slp1)
    return m.padya if m and m.padya else "UNKNOWN"

def verify_meter(verse_slp1, claimed):
    truth = classify_meter(verse_slp1)
    return (str(claimed).strip().lower() == truth.strip().lower()), truth

# ---------- robust answer parsing (script/diacritic/markdown tolerant) ----------
def _skel(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return "".join(c for c in s.lower() if "a" <= c <= "z")

@lru_cache(maxsize=1)
def _meter_skeletons():
    m = {}
    for name in known_meters():
        keys = {_skel(name)}
        try:
            keys.add(_skel(lipi.transliterate(name, Scheme.Slp1, Scheme.Iast)))
        except Exception:
            pass
        for k in keys:
            if k and k not in m:   # first writer wins; keeps names stable
                m[k] = name
    return m

def meter_from_text(raw):
    """Extract the canonical SLP1 meter name a model named, or None.
    Tolerates IAST diacritics, Devanagari, markdown, and full sentences."""
    if not raw or not raw.strip():
        return None
    try:
        if lipi.detect(raw) == Scheme.Devanagari:
            raw = lipi.transliterate(raw, Scheme.Devanagari, Scheme.Iast)
    except Exception:
        pass
    sk = _skel(raw)
    best = None
    for k, name in _meter_skeletons().items():
        if k and k in sk and (best is None or len(k) > len(best[0])):
            best = (k, name)
    return best[1] if best else None

@dataclass
class VerifyResult:
    correct: bool
    truth: str
    task: str

def verify(task, instance, claim):
    if task == "meter":
        ok, truth = verify_meter(instance["verse_slp1"], claim)
    else:
        raise ValueError(f"unknown task: {task}")
    return VerifyResult(correct=ok, truth=truth, task=task)
