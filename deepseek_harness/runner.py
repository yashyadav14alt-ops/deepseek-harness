from __future__ import annotations
import json, os, urllib.request, urllib.error
from pathlib import Path
from .models import Spec, RunResult, CaseResult
from .loader import load_spec
from .checks import evaluate_case
from .scoring import summarize

def _default_transport(url, headers, payload, timeout):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")

def _run_one(spec, case, timeout, transport):
    api_key = os.environ.get(spec.provider.api_key_env or "DEEPSEEK_API_KEY")
    if not api_key:
        err = f"API key environment variable {spec.provider.api_key_env!r} is not set"
        f = evaluate_case(case, "", error=err)
        return CaseResult(case.id, "error", "", err, f), f
    url = spec.provider.base_url.rstrip("/") + "/chat/completions"
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    payload = {"model": spec.provider.model, "messages": [{"role": "user", "content": case.prompt}]}
    try:
        status, body = transport(url, headers, payload, timeout)
    except Exception as e:
        err = f"Transport error: {e}"
        f = evaluate_case(case, "", error=err)
        return CaseResult(case.id, "error", "", err, f), f
    if status != 200:
        err = f"HTTP {status}: {body[:500]}"
        f = evaluate_case(case, "", error=err)
        return CaseResult(case.id, "error", "", err, f), f
    try:
        content = json.loads(body)["choices"][0]["message"]["content"]
        if not isinstance(content, str):
            raise ValueError("choices[0].message.content is not a string")
    except Exception as e:
        err = f"Failed to parse response: {e}; body: {str(body)[:500]}"
        f = evaluate_case(case, "", error=err)
        return CaseResult(case.id, "error", "", err, f), f
    f = evaluate_case(case, content)
    return CaseResult(case.id, "failed" if f else "passed", content, None, f), f

def run_spec(spec_or_path, send: bool = False, timeout: float = 30, transport=None) -> RunResult:
    spec = load_spec(spec_or_path) if isinstance(spec_or_path, (str, Path)) else spec_or_path
    mode = "send" if send else "dry-run"
    case_results, findings = [], []
    if not send:
        for case in spec.cases:
            case_results.append(CaseResult(case.id, "planned", "", None, []))
    else:
        t = transport or _default_transport
        for case in spec.cases:
            cr, f = _run_one(spec, case, timeout, t)
            case_results.append(cr); findings.extend(f)
    score, grade, passed = summarize(findings)
    return RunResult(name=spec.name, case_results=case_results, findings=findings,
                     score=score, grade=grade, passed=passed, mode=mode)
