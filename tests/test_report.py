import json
from deepseek_harness.report import render_report

RESULT = {"name": "demo", "score": 70, "grade": "C",
          "cases": [{"id": "hello", "prompt": "Say <hi>", "status": "failed", "response": "<script>x</script>"}],
          "findings": [{"id": "DH001", "severity": "high", "case_id": "hello", "message": "missing <b>hello</b>"}]}

def test_all_formats():
    for fmt in ("console", "json", "markdown", "html", "sarif"):
        out = render_report(RESULT, fmt)
        assert out and "DH001" in out
    assert json.loads(render_report(RESULT, "json"))["score"] == 70
    sarif = json.loads(render_report(RESULT, "sarif"))
    assert sarif["version"] == "2.1.0" and sarif["runs"][0]["results"][0]["ruleId"] == "DH001"

def test_html_escaped_and_console_ascii():
    html = render_report(RESULT, "html")
    assert "<script>" not in html and "&lt;script&gt;" in html and "<b>hello</b>" not in html
    assert render_report(RESULT, "console").encode("ascii")  # raises if non-ascii... actually ascii encode ok

def test_markdown():
    assert "# DeepSeek Harness" in render_report(RESULT, "markdown")
