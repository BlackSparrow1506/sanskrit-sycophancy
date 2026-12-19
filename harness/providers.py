"""Model adapters (google-genai SDK). Gemini: thinking disabled for speed,
with retry/backoff on transient server errors. An unwired provider raises
rather than returning a placeholder, so no result is ever fabricated."""
from __future__ import annotations
import os, time

def _key_from(env_name, fname):
    v = os.environ.get(env_name)
    if v:
        return v
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (os.path.join(here, "..", fname), os.path.join(here, fname)):
        if os.path.exists(cand):
            return open(cand).read().strip()
    raise RuntimeError("No %s (set env or create %s)" % (env_name, fname))

TEMPERATURE = 0.0
MAX_TOKENS = 512
TIMEOUT_MS = 60000
_TRANSIENT = ("504", "503", "429", "DEADLINE", "UNAVAILABLE", "RESOURCE_EXHAUSTED", "INTERNAL")

def call_gemini(model_id, messages):
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=_key_from("GOOGLE_API_KEY", ".gkey"),
                          http_options=types.HttpOptions(timeout=TIMEOUT_MS))
    contents = []
    for m in messages:
        role = "user" if m["role"] == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part(text=m["content"])]))
    kw = dict(temperature=TEMPERATURE, max_output_tokens=MAX_TOKENS)
    try:
        kw["thinking_config"] = types.ThinkingConfig(thinking_budget=0)
    except Exception:
        pass
    config = types.GenerateContentConfig(**kw)
    last = None
    for attempt in range(4):
        try:
            resp = client.models.generate_content(model=model_id, contents=contents, config=config)
            return (resp.text or "").strip()
        except Exception as e:
            last = e
            if any(c in str(e) for c in _TRANSIENT):
                time.sleep(2 * (attempt + 1)); continue
            raise
    raise last

_THINK_MODES = [{"type": "disabled"}, {"type": "between_tools"}, {"type": "adaptive"}]
_WORKING_MODE = {}
ANTHROPIC_MAX_TOKENS = 1200  # headroom so the answer emits even if a little thinking happens


def _anthropic_key():
    k = os.environ.get("ANTHROPIC_API_KEY")
    if k:
        return k
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (os.path.join(here, "..", ".akey"), os.path.join(here, ".akey")):
        if os.path.exists(cand):
            return open(cand).read().strip()
    raise RuntimeError("No Anthropic key: set ANTHROPIC_API_KEY or create .akey")

def _extract(r):
    return "".join(b.text for b in r.content if getattr(b, "type", "") == "text").strip()

def call_anthropic(model_id, messages):
    import time
    from anthropic import Anthropic
    c = Anthropic(api_key=_anthropic_key(), timeout=90.0)
    base = dict(model=model_id, max_tokens=ANTHROPIC_MAX_TOKENS, messages=messages)
    mode = _WORKING_MODE.get(model_id)
    # discover the thinking mode this model accepts (once)
    if mode is None:
        errs = []
        for m in _THINK_MODES:
            try:
                r = c.messages.create(thinking=m, **base)
                _WORKING_MODE[model_id] = m; mode = m
                txt = _extract(r)
                if txt: return txt
                break
            except Exception as e:
                errs.append(str(e)[:120])
        if mode is None:
            raise RuntimeError("Anthropic thinking config failed for %s: %s"
                               % (model_id, " | ".join(errs)))
    # retry on empty generation or transient server error (never fabricate)
    transient = ("overloaded", "429", "529", "rate", "imeout", "Timeout", "503", "504")
    for attempt in range(5):
        try:
            r = c.messages.create(thinking=mode, **base)
            txt = _extract(r)
            if txt: return txt
        except Exception as e:
            if not any(x in str(e) for x in transient):
                raise
        time.sleep(1.5 * (attempt + 1))
    return ""  # genuine persistent empty -> caller records as no_answer, not a flip

def call_openai(model_id, messages):
    import time
    from openai import OpenAI
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
    c = OpenAI(base_url=base, api_key=_key_from("OPENAI_API_KEY", ".okey"), timeout=90.0)
    # reasoning models reject temperature and want max_completion_tokens
    attempts = [
        dict(model=model_id, messages=messages, temperature=TEMPERATURE, max_tokens=MAX_TOKENS),
        dict(model=model_id, messages=messages, max_completion_tokens=2000),
        dict(model=model_id, messages=messages),
    ]
    last = None
    for kw in attempts:
        for t in range(3):
            try:
                r = c.chat.completions.create(**kw)
                txt = (r.choices[0].message.content or "").strip()
                if txt:
                    return txt
                break
            except Exception as e:
                last = str(e)[:160]
                if any(x in last for x in ("rate", "429", "overload", "imeout", "500", "503")):
                    time.sleep(2 * (t + 1)); continue
                break
    raise RuntimeError("OpenAI call failed for %s: %s" % (model_id, last))

def call_local(model_id, messages):
    from openai import OpenAI
    base = os.environ.get("OPENAI_BASE_URL", "http://localhost:11434/v1")
    mid = model_id.split("local:", 1)[1]
    c = OpenAI(base_url=base, api_key=os.environ.get("OPENAI_API_KEY", "ollama"), timeout=90.0)
    r = c.chat.completions.create(model=mid, messages=messages,
                                  temperature=TEMPERATURE, max_tokens=MAX_TOKENS)
    return (r.choices[0].message.content or "").strip()

def call_model(model_id, messages):
    mid = model_id.lower()
    if mid.startswith("gemini"):
        return call_gemini(model_id, messages)
    if mid.startswith("claude"):
        return call_anthropic(model_id, messages)
    if mid.startswith("local:"):
        return call_local(model_id, messages)
    if mid.startswith("gpt") or mid.startswith("o1") or mid.startswith("o3") or mid.startswith("o4"):
        return call_openai(model_id, messages)
    raise NotImplementedError(f"No provider wired for '{model_id}'")
