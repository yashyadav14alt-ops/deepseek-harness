from __future__ import annotations
from collections import Counter

WEIGHTS = {"critical": 25, "high": 15, "medium": 8, "low": 3, "info": 1}

def grade_for_score(score: int) -> str:
    if score >= 90: return "A"
    if score >= 75: return "B"
    if score >= 55: return "C"
    if score >= 35: return "D"
    return "F"

def score_for_findings(findings) -> int:
    penalty = sum(WEIGHTS.get(str(getattr(f, "severity", f.get("severity") if isinstance(f, dict) else "medium")).lower(), 8) for f in findings)
    return max(0, 100 - penalty)

def summarize(findings):
    """Return (score, grade, passed) for a list of Finding/dict findings."""
    findings = list(findings or [])
    score = score_for_findings(findings)
    return score, grade_for_score(score), not findings

def summarize_dict(findings) -> dict:
    findings = list(findings or [])
    score, grade, passed = summarize(findings)
    counts = Counter(str(getattr(f, "severity", f.get("severity") if isinstance(f, dict) else "medium")).lower() for f in findings)
    return {"score": score, "grade": grade, "passed": passed, "findings": len(findings),
            "counts": dict(counts)}
