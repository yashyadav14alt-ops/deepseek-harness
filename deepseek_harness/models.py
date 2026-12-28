from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

SEVERITIES = ("critical", "high", "medium", "low", "info")

def _norm_sev(v: Any) -> str:
    s = str(v or "medium").lower().strip()
    return s if s in SEVERITIES else s  # loader validates; keep raw for validation there

@dataclass
class Provider:
    base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-chat"
    api_key_env: str = "DEEPSEEK_API_KEY"

@dataclass
class Case:
    id: str
    prompt: str
    expect_contains: list[str] = field(default_factory=list)
    forbid_contains: list[str] = field(default_factory=list)
    min_chars: int = 1
    max_chars: int | None = None
    severity: str = "medium"

@dataclass
class Spec:
    name: str
    provider: Provider = field(default_factory=Provider)
    cases: list[Case] = field(default_factory=list)
    source: str | None = None

@dataclass
class Finding:
    code: str
    severity: str
    title: str
    case_id: str
    detail: str = ""
    recommendation: str = ""
    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "severity": self.severity, "title": self.title,
                "case_id": self.case_id, "detail": self.detail, "recommendation": self.recommendation}

@dataclass
class RunResult:
    name: str
    case_results: list[Any] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    score: int = 100
    grade: str = "A"
    passed: bool = True
    mode: str = "dry-run"
    def to_dict(self) -> dict[str, Any]:
        crs = []
        for c in self.case_results:
            crs.append(c.to_dict() if hasattr(c, "to_dict") else c)
        return {"name": self.name, "case_results": crs,
                "findings": [f.to_dict() if isinstance(f, Finding) else f for f in self.findings],
                "score": self.score, "grade": self.grade, "passed": self.passed, "mode": self.mode}

@dataclass
class CaseResult:
    case_id: str
    status: str  # planned | passed | failed | error
    response_text: str = ""
    error: str | None = None
    findings: list[Finding] = field(default_factory=list)
    @property
    def id(self) -> str: return self.case_id
    def __getitem__(self, key: str):
        if key in ("id", "case_id"): return self.case_id
        if key == "findings": return self.findings
        return getattr(self, key)
    def get(self, key, default=None):
        try: return self[key]
        except Exception: return default
    def to_dict(self) -> dict[str, Any]:
        return {"case_id": self.case_id, "id": self.case_id, "status": self.status,
                "response_text": self.response_text, "error": self.error,
                "findings": [f.to_dict() if isinstance(f, Finding) else f for f in self.findings]}
