import json, os
import pytest
from deepseek_harness.loader import load_spec
from deepseek_harness.runner import run_spec

@pytest.fixture
def spec_path(tmp_path):
    p = tmp_path/"spec.json"
    p.write_text(json.dumps({"name":"demo","cases":[
        {"id":"hello","prompt":"Say hello","expect_contains":["hello"],"severity":"high"},
        {"id":"bye","prompt":"Say bye","expect_contains":["bye"],"forbid_contains":["hello"]}]}), encoding="utf-8")
    return p

def test_loader_defaults(spec_path):
    s = load_spec(spec_path)
    assert s.provider.model=="deepseek-chat" and s.provider.base_url=="https://api.deepseek.com"
    assert s.provider.api_key_env=="DEEPSEEK_API_KEY" and s.source==str(spec_path)

def test_loader_invalid(tmp_path):
    p=tmp_path/"bad.json"; p.write_text("{nope")
    with pytest.raises(ValueError): load_spec(p)
    p.write_text(json.dumps({"name":"x","cases":[{"id":"a"}]}))
    with pytest.raises(ValueError): load_spec(p)

def test_dry_run_no_network(spec_path):
    def boom(*a): raise AssertionError("network called")
    r = run_spec(spec_path, send=False, transport=boom)
    assert r.mode=="dry-run" and r.passed and r.score==100 and r.grade=="A"
    assert [c.status for c in r.case_results]==["planned","planned"]

def test_send_with_transport(spec_path, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY","test-key")
    seen={}
    def transport(url, headers, payload, timeout):
        seen.update(url=url, headers=headers, payload=payload, timeout=timeout)
        content = "hello" if payload["messages"][0]["content"]=="Say hello" else "bye hello"
        return 200, json.dumps({"choices":[{"message":{"content":content}}]})
    r = run_spec(spec_path, send=True, timeout=7, transport=transport)
    assert seen["url"].endswith("/chat/completions") and seen["timeout"]==7
    assert seen["headers"]["Authorization"]=="Bearer test-key"
    assert seen["payload"]["model"]=="deepseek-chat"
    assert r.case_results[0]["status"]=="passed"
    # second case: DH002 forbidden hello
    assert r.case_results[1].status=="failed"
    assert [f.code for f in r.findings]==["DH002"]
    assert not r.passed

def test_send_http_error(spec_path, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY","k")
    r = run_spec(spec_path, send=True, transport=lambda *a: (500, "oops"))
    assert [f.code for f in r.findings]==["DH005","DH005"]
    assert all(c.status=="error" for c in r.case_results)

def test_send_missing_key(spec_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    r = run_spec(spec_path, send=True, transport=lambda *a: (_ for _ in ()).throw(AssertionError("called")))
    assert [f.code for f in r.findings]==["DH005","DH005"]

def test_send_transport_exception(spec_path, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY","k")
    def t(*a): raise TimeoutError("slow")
    r = run_spec(spec_path, send=True, transport=t)
    assert {f.code for f in r.findings}=={"DH005"} and not r.passed
