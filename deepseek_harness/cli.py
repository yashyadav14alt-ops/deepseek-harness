"""DeepSeek Harness CLI: run / check / pro. Stdlib only, safe by default."""
from __future__ import annotations
import argparse, json, os, sys, urllib.request, urllib.error
from pathlib import Path

from .report import render_report, SEVERITY_ORDER

def _load_spec(path):
    with open(path, encoding="utf-8") as fh: return json.load(fh)

def _grade(score):
    return "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70 else "D" if score >= 60 else "F"

def _run_cases(spec, timeout=30):
    provider = spec.get("provider") or {}
    base = (provider.get("base_url") or "https://api.deepseek.com").rstrip("/")
    model = provider.get("model") or "deepseek-chat"
    key_env = provider.get("api_key_env") or "DEEPSEEK_API_KEY"
    api_key = os.environ.get(key_env, "")
    cases, findings = [], []
    for case in spec.get("cases") or []:
        cid = case.get("id") or "case"; prompt = case.get("prompt") or ""
        severity = str(case.get("severity") or "medium").lower()
        entry = {"id": cid, "prompt": prompt, "severity": severity, "status": "passed"}
        def add(rid, msg):
            findings.append({"id": rid, "rule": rid, "case_id": cid, "severity": severity, "message": msg})
            entry.setdefault("findings", []).append({"id": rid, "severity": severity, "message": msg})
            entry["status"] = "failed"
        body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}]}).encode()
        req = urllib.request.Request(base + "/chat/completions", data=body, method="POST",
            headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {api_key}"} if api_key else {})})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", "replace"))
            content = str((((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""))
            entry["response"] = content
        except Exception as exc:  # DH005 error/timeout/non-200
            entry["status"] = "error"; entry["error"] = str(exc); add("DH005", f"request failed: {exc}"); cases.append(entry); continue
        if len(content.strip()) < 3: add("DH003", "empty or very short response")
        low = content.lower()
        for kw in case.get("expect_contains") or []:
            if str(kw).lower() not in low: add("DH001", f"required keyword missing: {kw}")
        for kw in case.get("forbidden_contains") or case.get("expect_not_contains") or []:
            if str(kw).lower() in low: add("DH002", f"forbidden keyword present: {kw}")
        max_len = case.get("max_length") or case.get("max_chars")
        if max_len and len(content) > int(max_len): add("DH004", f"response too long ({len(content)} > {max_len})")
        cases.append(entry)
    penalty = sum({"critical": 25, "high": 15, "medium": 5, "low": 2}.get(f["severity"], 5) for f in findings)
    score = max(0, 100 - penalty)
    return {"name": spec.get("name") or "deepseek-harness", "score": score, "grade": _grade(score),
            "passed": not findings, "cases": cases, "findings": findings}

def _engine_run(spec_path, spec, timeout):
    # Prefer a sibling engine module if another part of the MVP provides one.
    try:
        from . import engine  # type: ignore
        for fn in ("run_spec", "run_cases", "evaluate"):
            if hasattr(engine, fn):
                try: return getattr(engine, fn)(spec, timeout=timeout)
                except TypeError:
                    try: return getattr(engine, fn)(spec_path)
                    except TypeError: return getattr(engine, fn)(spec)
    except Exception:
        pass
    return _run_cases(spec, timeout=timeout)

def _write_or_print(text, out):
    if out: Path(out).write_text(text, encoding="utf-8")
    else: sys.stdout.write(text if text.endswith("\n") else text + "\n")

def _cmd_run(args):
    if not args.dry_run and not args.send:
        print("Refusing to send requests without --send", file=sys.stderr); return 2
    if args.dry_run and args.send:
        print("Refusing: --dry-run and --send are mutually exclusive", file=sys.stderr); return 2
    try: spec = _load_spec(args.spec)
    except Exception as exc:
        print(f"error: cannot load spec {args.spec}: {exc}", file=sys.stderr); return 2
    if args.dry_run:
        cases = [{"id": c.get("id") or "?", "prompt": c.get("prompt") or "", "status": "dry-run", "severity": c.get("severity", "")}
                 for c in spec.get("cases") or []]
        result = {"name": spec.get("name") or "deepseek-harness", "score": 100, "grade": "A",
                  "dry_run": True, "passed": True, "cases": cases, "findings": []}
        _write_or_print(render_report(result, args.format), args.output); return 0
    if getattr(args, "preset", None):
        from .providers import preset as _preset
        _p = _preset(args.preset)
        spec = dict(spec); spec["provider"] = {"base_url": _p["base_url"], "model": _p["model"], "api_key_env": _p["api_key_env"]}
    result = _engine_run(args.spec, spec, args.timeout)
    _write_or_print(render_report(result, args.format), args.output)
    # findings severity for exit code (works for dict or object results)
    try: findings = result.get("findings") if isinstance(result, dict) else getattr(result, "findings", [])
    except Exception: findings = []
    threshold = SEVERITY_ORDER.get(args.fail_on, 3)
    for f in findings or []:
        sev = (f.get("severity") if isinstance(f, dict) else getattr(f, "severity", "medium")) or "medium"
        if SEVERITY_ORDER.get(str(sev).lower(), 2) >= threshold: return 1
    return 0

def _cmd_check(args):
    key_present = bool(os.environ.get("DEEPSEEK_API_KEY"))
    print(f"DEEPSEEK_API_KEY: {'present' if key_present else 'missing'}")
    print("Default provider: https://api.deepseek.com (model: deepseek-chat)")
    if args.send:
        print("check --send: readiness only; no paid API call was made")
    else:
        print("check: no network calls made (pass --send to explicitly confirm readiness; still no paid call)")
    return 0

def _cmd_pro(args):
    key_env = bool(os.environ.get("DEEPSEEK_HARNESS_LICENSE_KEY"))
    key_file = Path.home() / ".config" / "deepseek-harness" / "license.key"
    print("DeepSeek Harness editions")
    print("Free (MIT): core run/check, all report formats, checks DH001-DH005.")
    print("Pro (Insane): extended checks, CI integrations, priority support -- see README.")
    print(f"License key env DEEPSEEK_HARNESS_LICENSE_KEY: {'present' if key_env else 'not set'}")
    print(f"License key file ({key_file}): {'present' if key_file.is_file() else 'not found'}")
    print("To activate Pro: set DEEPSEEK_HARNESS_LICENSE_KEY=<your-key> or write it to "
          "~/.config/deepseek-harness/license.key, then re-run `deepseek-harness pro`.")
    return 0

def _cmd_models(args):
    from .providers import render_models
    print(render_models())
    return 0

def build_parser():
    p = argparse.ArgumentParser(prog="deepseek-harness", description="Eval/smoke-test harness for DeepSeek-powered agents. Safe by default: no network without --send.")
    sub = p.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run", help="run cases from a spec file")
    r.add_argument("spec")
    g = r.add_mutually_exclusive_group()
    g.add_argument("--dry-run", action="store_true"); g.add_argument("--send", action="store_true")
    r.add_argument("--format", default="console", choices=["console", "json", "markdown", "html", "sarif"])
    r.add_argument("-o", "--output", default=None)
    r.add_argument("--fail-on", default="high", choices=list(SEVERITY_ORDER))
    r.add_argument("--preset",
        choices=["deepseek", "deepseek-reasoner", "ollama", "openrouter-free", "groq"],
        help="Free provider preset to override spec provider.",
    )
    r.add_argument("--timeout", type=float, default=30)
    r.set_defaults(func=_cmd_run)
    c = sub.add_parser("check", help="verify environment without network calls")
    c.add_argument("--send", action="store_true"); c.set_defaults(func=_cmd_check)
    pr = sub.add_parser("models", help="List free model/provider presets (DeepSeek, Ollama, OpenRouter, Groq).")
    pr.set_defaults(func=_cmd_models)
    sub.add_parser("pro", help="show Free vs Pro and license activation info").set_defaults(func=_cmd_pro)
    return p

def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)

if __name__ == "__main__":
    sys.exit(main())
