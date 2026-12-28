from __future__ import annotations
import json
from pathlib import Path
from .models import Provider, Case, Spec, SEVERITIES

def _str_list(v, field_name, ctx):
    if v is None: return []
    if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
        raise ValueError(f"{ctx}: '{field_name}' must be a list of strings")
    return list(v)

def load_spec(path) -> Spec:
    p = Path(path)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in {p}: {e}") from e
    if not isinstance(data, dict):
        raise ValueError("Spec must be a JSON object")
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Spec 'name' is required and must be a non-empty string")
    prov_raw = data.get("provider") or {}
    if not isinstance(prov_raw, dict):
        raise ValueError("'provider' must be an object")
    provider = Provider(
        base_url=str(prov_raw.get("base_url") or "https://api.deepseek.com"),
        model=str(prov_raw.get("model") or "deepseek-chat"),
        api_key_env=str(prov_raw.get("api_key_env") or "DEEPSEEK_API_KEY"),
    )
    cases_raw = data.get("cases")
    if not isinstance(cases_raw, list) or not cases_raw:
        raise ValueError("Spec 'cases' must be a non-empty list")
    cases = []
    seen = set()
    for i, raw in enumerate(cases_raw):
        ctx = f"cases[{i}]"
        if not isinstance(raw, dict):
            raise ValueError(f"{ctx} must be an object")
        cid, prompt = raw.get("id"), raw.get("prompt")
        if not isinstance(cid, str) or not cid.strip():
            raise ValueError(f"{ctx}.id is required")
        if cid in seen:
            raise ValueError(f"duplicate case id: {cid!r}")
        seen.add(cid)
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError(f"{ctx}.prompt is required")
        severity = str(raw.get("severity") or "medium").lower()
        if severity not in SEVERITIES:
            raise ValueError(f"{ctx}.severity must be one of {SEVERITIES}, got {severity!r}")
        min_chars = raw.get("min_chars", 1)
        max_chars = raw.get("max_chars")
        if not isinstance(min_chars, int) or isinstance(min_chars, bool) or min_chars < 0:
            raise ValueError(f"{ctx}.min_chars must be a non-negative integer")
        if max_chars is not None and (not isinstance(max_chars, int) or isinstance(max_chars, bool) or max_chars < 0):
            raise ValueError(f"{ctx}.max_chars must be a non-negative integer or null")
        cases.append(Case(id=cid, prompt=prompt,
            expect_contains=_str_list(raw.get("expect_contains"), "expect_contains", ctx),
            forbid_contains=_str_list(raw.get("forbid_contains"), "forbid_contains", ctx),
            min_chars=min_chars, max_chars=max_chars, severity=severity))
    return Spec(name=name, provider=provider, cases=cases, source=str(p))
