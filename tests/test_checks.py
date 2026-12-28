from deepseek_harness.models import Case
from deepseek_harness.checks import evaluate_case
from deepseek_harness.scoring import summarize, grade_for_score, WEIGHTS

def case(**kw):
    d = dict(id="t", prompt="p", expect_contains=["hello"], severity="high")
    d.update(kw); return Case(**d)

def codes(fs): return [f.code for f in fs]

def test_pass():
    assert evaluate_case(case(), "Say HELLO there") == []

def test_dh001_missing_case_insensitive():
    assert codes(evaluate_case(case(), "bye")) == ["DH001"]

def test_dh002_forbidden():
    assert "DH002" in codes(evaluate_case(case(forbid_contains=["secret"]), "hello SECRET"))

def test_dh003_short():
    assert "DH003" in codes(evaluate_case(case(min_chars=10), "hi"))

def test_dh004_long():
    assert "DH004" in codes(evaluate_case(case(max_chars=3), "hello world"))

def test_dh005_error_only():
    fs = evaluate_case(case(), "", error="timeout")
    assert codes(fs) == ["DH005"] and fs[0].case_id == "t"

def test_scoring():
    assert WEIGHTS == {"critical":25,"high":15,"medium":8,"low":3,"info":1}
    assert grade_for_score(90)=="A" and grade_for_score(89)=="B" and grade_for_score(75)=="B"
    assert grade_for_score(55)=="C" and grade_for_score(35)=="D" and grade_for_score(34)=="F"
    fs = evaluate_case(case(), "nope")
    score, grade, passed = summarize(fs)
    assert score == 85 and grade == "B" and not passed
    assert summarize([]) == (100, "A", True)
