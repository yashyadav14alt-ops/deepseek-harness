"""Render harness results as console/json/markdown/html/sarif (stdlib only)."""
from __future__ import annotations
import html, json

SEVERITY_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}

def _get(obj, *names, default=None):
    for n in names:
        if isinstance(obj, dict) and n in obj:
            return obj[n]
        if hasattr(obj, n):
            v = getattr(obj, n)
            return v() if callable(v) and n in ("to_dict",) else v
    return default

def _to_dict(obj):
    if isinstance(obj, dict): return obj
    if hasattr(obj, "to_dict"):
        try: return obj.to_dict()
        except TypeError: pass
    if hasattr(obj, "__dict__"): return dict(vars(obj))
    return {"value": str(obj)}

def normalize(result):
    r = _to_dict(result)
    findings = [_to_dict(f) for f in (r.get("findings") or [])]
    cases = [_to_dict(c) for c in (r.get("cases") or r.get("results") or [])]
    # derive findings from cases if needed
    if not findings:
        for c in cases:
            for f in c.get("findings") or []:
                fd = _to_dict(f); fd.setdefault("case_id", c.get("id") or c.get("case_id")); findings.append(fd)
    name = r.get("name") or r.get("spec_name") or (r.get("spec") or {}).get("name") if isinstance(r.get("spec"), dict) else r.get("name") or r.get("spec_name") or "deepseek-harness"
    score = r.get("score", 100 if not findings else 0)
    grade = r.get("grade") or ("A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70 else "D" if score >= 60 else "F")
    return {"name": name, "score": score, "grade": grade, "findings": findings, "cases": cases,
            "passed": r.get("passed", not findings), "dry_run": bool(r.get("dry_run")), "raw": r}

def _ascii(s):
    return str(s).encode("ascii", "replace").decode("ascii")

def render_console(n):
    lines = [f"DeepSeek Harness: {n['name']}", f"Score: {n['score']}/100  Grade: {n['grade']}",
             f"Cases: {len(n['cases'])}  Findings: {len(n['findings'])}"]
    if n["dry_run"]: lines.append("Mode: dry-run (no requests sent)")
    for c in n["cases"]:
        cid = c.get("id") or c.get("case_id") or "?"
        status = c.get("status") or ("dry-run" if n["dry_run"] else "ran")
        lines.append(f"- [{status}] {cid}: {c.get('prompt','')}")
        if c.get("response") or c.get("output"): lines.append(f"    response: {str(c.get('response') or c.get('output'))[:200]}")
        if c.get("error"): lines.append(f"    error: {c.get('error')}")
    for f in n["findings"]:
        lines.append(f"[{str(f.get('severity','low')).upper()}] {f.get('id') or f.get('rule') or f.get('code','?')} "
                     f"case={f.get('case_id') or f.get('case') or '?'}: {f.get('message','')}")
    return _ascii("\n".join(str(x) for x in lines) + "\n")

def render_markdown(n):
    lines = [f"# DeepSeek Harness Report: {n['name']}", "", f"- Score: {n['score']}/100",
             f"- Grade: {n['grade']}", f"- Cases: {len(n['cases'])}", f"- Findings: {len(n['findings'])}", ""]
    if n["cases"]:
        lines += ["## Cases", "", "| Case | Status | Prompt |", "|---|---|---|"]
        for c in n["cases"]:
            esc = lambda v: str(v or "").replace("|", "\\|").replace("\n", " ")
            lines.append(f"| {esc(c.get('id') or c.get('case_id'))} | {esc(c.get('status') or '')} | {esc(c.get('prompt'))} |")
        lines.append("")
    if n["findings"]:
        lines += ["## Findings", "", "| Rule | Severity | Case | Message |", "|---|---|---|---|"]
        for f in n["findings"]:
            esc = lambda v: str(v or "").replace("|", "\\|").replace("\n", " ")
            lines.append(f"| {esc(f.get('id') or f.get('rule') or f.get('code'))} | {esc(f.get('severity'))} | {esc(f.get('case_id') or f.get('case'))} | {esc(f.get('message'))} |")
    return "\n".join(lines) + "\n"

def render_html(n):
    e = html.escape
    rows = "".join(f"<tr><td>{e(str(f.get('id') or f.get('rule') or f.get('code','')))}</td><td>{e(str(f.get('severity','')))}</td>"
                   f"<td>{e(str(f.get('case_id') or f.get('case','')))}</td><td>{e(str(f.get('message','')))}</td></tr>" for f in n["findings"])
    case_rows = "".join(f"<tr><td>{e(str(c.get('id') or c.get('case_id','')))}</td><td>{e(str(c.get('status','')))}</td>"
                        f"<td>{e(str(c.get('prompt','')))}</td><td>{e(str(c.get('response') or c.get('output') or c.get('error','')))}</td></tr>" for c in n["cases"])
    return ("<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\"><title>DeepSeek Harness Report</title></head><body>"
            f"<h1>DeepSeek Harness Report: {e(str(n['name']))}</h1>"
            f"<p>Score: {e(str(n['score']))}/100 &middot; Grade: {e(str(n['grade']))} &middot; Findings: {len(n['findings'])}</p>"
            "<h2>Cases</h2><table><tr><th>Case</th><th>Status</th><th>Prompt</th><th>Response</th></tr>" + case_rows + "</table>"
            "<h2>Findings</h2><table><tr><th>Rule</th><th>Severity</th><th>Case</th><th>Message</th></tr>" + rows + "</table></body></html>\n")

def render_sarif(n):
    rules = {}
    results = []
    for f in n["findings"]:
        rid = str(f.get("id") or f.get("rule") or f.get("code") or "DH000")
        if rid not in rules:
            rules[rid] = {"id": rid, "name": rid, "shortDescription": {"text": str(f.get("message") or rid)},
                          "fullDescription": {"text": str(f.get("message") or rid)}}
        sev = str(f.get("severity") or "medium").lower()
        level = "error" if sev in ("high", "critical") else "warning" if sev == "medium" else "note"
        results.append({"ruleId": rid, "level": level,
                        "message": {"text": str(f.get("message") or rid)},
                        "locations": [{"physicalLocation": {"artifactLocation": {"uri": "spec.json"},
                                            "region": {"startLine": 1}}}]})
    return json.dumps({"version": "2.1.0", "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
                       "runs": [{"tool": {"driver": {"name": "deepseek-harness", "version": "0.1.0",
                                                       "rules": list(rules.values())}}, "results": results}]}, indent=2) + "\n"

def render_json(n):
    return json.dumps({"name": n["name"], "score": n["score"], "grade": n["grade"], "passed": n["passed"],
                       "dry_run": n["dry_run"], "cases": n["cases"], "findings": n["findings"]}, indent=2) + "\n"

FORMATS = ("console", "json", "markdown", "html", "sarif")

def render_report(result, fmt="console"):
    fmt = (fmt or "console").lower()
    n = normalize(result)
    if fmt == "console": return render_console(n)
    if fmt == "json": return render_json(n)
    if fmt == "markdown": return render_markdown(n)
    if fmt == "html": return render_html(n)
    if fmt == "sarif": return render_sarif(n)
    raise ValueError(f"unknown format: {fmt} (choose from {', '.join(FORMATS)})")
