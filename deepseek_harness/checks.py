from __future__ import annotations
from .models import Case, Finding

def evaluate_case(case: Case, response_text, error=None) -> list[Finding]:
    findings: list[Finding] = []
    sev = (case.severity or "medium").lower()
    text = response_text or ""
    if error is not None:
        findings.append(Finding("DH005", sev, "Provider error", case.id,
            str(error), "Check provider URL, API key, and network; then re-run."))
        return findings
    low = text.lower()
    for needle in (case.expect_contains or []):
        if needle.lower() not in low:
            findings.append(Finding("DH001", sev, "Required keyword missing", case.id,
                f"Expected response to contain {needle!r} (case-insensitive).",
                "Adjust the prompt or expected keywords if this output is acceptable."))
    for needle in (case.forbid_contains or []):
        if needle.lower() in low:
            findings.append(Finding("DH002", sev, "Forbidden keyword present", case.id,
                f"Response contains forbidden {needle!r} (case-insensitive).",
                "Remove the forbidden content from the prompt/output or update expectations."))
    min_chars = case.min_chars if case.min_chars is not None else 1
    if len(text.strip()) < min_chars:
        findings.append(Finding("DH003", sev, "Empty or short response", case.id,
            f"Response length {len(text.strip())} is below minimum {min_chars} characters.",
            "Check the provider response and prompt; increase verbosity if needed."))
    if case.max_chars is not None and len(text) > case.max_chars:
        findings.append(Finding("DH004", sev, "Response too long", case.id,
            f"Response length {len(text)} exceeds maximum {case.max_chars} characters.",
            "Constrain output length in the prompt or raise max_chars."))
    return findings
