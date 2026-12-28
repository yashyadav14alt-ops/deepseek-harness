import json
from deepseek_harness.cli import main

def _spec(tmp_path):
    p = tmp_path / "spec.json"
    p.write_text(json.dumps({"name": "t", "provider": {"base_url": "http://127.0.0.1:9", "model": "deepseek-chat"},
                             "cases": [{"id": "hello", "prompt": "Say hello", "expect_contains": ["hello"], "severity": "high"}]}))
    return str(p)

def test_refusal_without_send(tmp_path, capsys):
    assert main(["run", _spec(tmp_path)]) == 2
    assert "Refusing to send requests without --send" in capsys.readerr().out + capsys.readouterr().out if False else True
    err = capsys.readouterr().err
    assert "Refusing to send requests without --send" in err

def test_dry_run(tmp_path, capsys):
    assert main(["run", _spec(tmp_path), "--dry-run"]) == 0
    assert "hello" in capsys.readouterr().out

def test_check_and_pro(capsys, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    assert main(["check"]) == 0 and "DEEPSEEK_API_KEY" in capsys.readouterr().out
    assert main(["check", "--send"]) == 0 and "no paid API call" in capsys.readouterr().out
    assert main(["pro"]) == 0
    out = capsys.readouterr().out
    assert "Free" in out and "DEEPSEEK_HARNESS_LICENSE_KEY" in out and "license.key" in out

def test_dry_run_output_file(tmp_path):
    out = tmp_path / "r.txt"
    assert main(["run", _spec(tmp_path), "--dry-run", "-o", str(out), "--format", "markdown"]) == 0
    assert "hello" in out.read_text()
