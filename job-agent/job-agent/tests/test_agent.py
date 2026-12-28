import json, os, sys, datetime as dt
from unittest import mock
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "agent"))
import llm, collect, match, report

PROFILE = json.load(open(os.path.join(os.path.dirname(__file__), "..", "profile.example.json")))
FUT = (dt.date.today() + dt.timedelta(days=10)).strftime("%d-%m-%Y")
PAST = (dt.date.today() - dt.timedelta(days=3)).strftime("%d-%m-%Y")

# ---------- llm ----------
@pytest.mark.parametrize("txt,exp", [
    ('[{"a":1}]', [{"a": 1}]),
    ('```json\n{"a":2}\n```', {"a": 2}),
    ('Here you go: [{"x":"y"}] thanks', [{"x": "y"}]),
    ("no json here", None),
])
def test_extract_json(txt, exp):
    assert llm._extract_json(txt) == exp

def test_ask_falls_back_to_groq():
    with mock.patch.object(llm, "gemini", side_effect=RuntimeError("down")), \
         mock.patch.object(llm, "groq", return_value='[{"ok":1}]'):
        data, src = llm.ask("hi")
    assert data == [{"ok": 1}] and src == []

def test_ask_search_without_gemini_returns_empty():
    with mock.patch.object(llm, "gemini", side_effect=RuntimeError("down")):
        assert llm.ask("hi", search=True) == (None, [])

def test_gemini_needs_key(monkeypatch):
    monkeypatch.setattr(llm, "GEMINI_KEY", "")
    with pytest.raises(RuntimeError):
        llm.gemini("x")

def test_gemini_parses_grounding(monkeypatch):
    monkeypatch.setattr(llm, "GEMINI_KEY", "k")
    resp = mock.Mock(status_code=200)
    resp.raise_for_status = lambda: None
    resp.json = lambda: {"candidates": [{"content": {"parts": [{"text": "hi"}]},
                         "groundingMetadata": {"groundingChunks": [{"web": {"uri": "https://a.gov.in"}}]}}]}
    with mock.patch("requests.post", return_value=resp):
        assert llm.gemini("x", search=True) == ("hi", ["https://a.gov.in"])

def test_gemini_retries_on_429(monkeypatch):
    monkeypatch.setattr(llm, "GEMINI_KEY", "k"); monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    busy = mock.Mock(status_code=429)
    with mock.patch("requests.post", return_value=busy), pytest.raises(RuntimeError):
        llm.gemini("x")

# ---------- collect ----------
HTML = """<table>
<tr><td>28-Dec-2026</td><td><a href="/files/jobs/yp.pdf">Young Professional-I recruitment</a></td><td>10-Jan-2027</td></tr>
<tr><td><a href="/results.pdf">Result of interview for SRF</a></td></tr>
<tr><td><a href="/about">About us page of the institute</a></td></tr>
<tr><td><a href="mailto:x@y.in">Walk-in interview contact email address</a></td></tr>
</table>"""

def test_scrape_filters_and_absolutises():
    resp = mock.Mock(text=HTML)
    with mock.patch("requests.get", return_value=resp):
        out = collect.scrape({"name": "IARI", "url": "https://iari.res.in/jobs.php"}, "govt_contract")
    assert len(out) == 1
    assert out[0]["link"] == "https://iari.res.in/files/jobs/yp.pdf"
    assert "28-Dec-2026" in out[0]["dates_seen"]

def test_scrape_survives_network_error():
    with mock.patch("requests.get", side_effect=Exception("boom")):
        assert collect.scrape({"name": "X", "url": "https://x"}, "govt_exam") == []

def test_ai_search_builds_items():
    fake = ([{"org": "ICMR", "post": "YP-I", "last_date": FUT, "link": "https://icmr.gov.in/a.pdf"}, {"bad": 1}, "junk"], ["https://src"])
    with mock.patch.object(collect, "ask", return_value=fake):
        out = collect.ai_search("q", "govt_contract", PROFILE)
    assert len(out) == 1 and out[0]["via"] == "ai_search" and out[0]["grounding"] == ["https://src"]

def test_collect_dedupes(monkeypatch):
    item = {"id": "same", "type": "govt_contract", "title": "t", "link": "l", "org": "o"}
    monkeypatch.setattr(collect, "scrape", lambda s, k: [dict(item)])
    monkeypatch.setattr(collect, "ai_search", lambda q, k, p: [])
    monkeypatch.setattr(collect.time, "sleep", lambda s: None)
    src = {"govt_contract": [{"name": "a", "url": "u"}, {"name": "b", "url": "u2"}]}
    assert len(collect.collect(PROFILE, src)) == 1

# ---------- match ----------
def test_age_on():
    assert match.age_on("2003-01-10", dt.date(2026, 12, 28)) == 23
    assert match.age_on("2003-01-10", dt.date(2027, 1, 10)) == 24

@pytest.mark.parametrize("s", ["07-01-2027", "07/01/2027", "07.01.2027", "7 Jan 2027", "2027-01-07"])
def test_parse_date_formats(s):
    assert match.parse_date(s) == dt.date(2027, 1, 7)

def test_parse_date_bad():
    assert match.parse_date("soon") is None

def test_match_keeps_eligible_future_sorted():
    items = [{"id": str(i), "type": "govt_contract", "title": f"t{i}", "link": f"l{i}", "org": "o"} for i in range(4)]
    verdicts = [
        {"id": "0", "eligible": "yes", "score": 90, "last_date": FUT},
        {"id": "1", "eligible": "no", "score": 10, "last_date": FUT},
        {"id": "2", "eligible": "likely", "score": 60, "last_date": PAST},   # expired -> dropped
        {"id": "3", "eligible": "likely", "score": 70, "last_date": ""},     # unknown date -> kept, sorted last
        {"id": "ghost", "eligible": "yes"},                                  # unknown id -> ignored
    ]
    with mock.patch.object(match, "judge", return_value=verdicts):
        out = match.match(items, PROFILE)
    assert [o["id"] for o in out] == ["0", "3"]
    assert out[0]["link"] == "l0"   # original fields kept

def test_match_survives_ai_failure():
    with mock.patch.object(match, "judge", side_effect=Exception("x")):
        assert match.match([{"id": "1", "type": "govt_exam", "title": "t", "link": "l"}], PROFILE) == []

def test_match_batches():
    items = [{"id": str(i), "type": "govt_exam", "title": "t", "link": "l"} for i in range(25)]
    with mock.patch.object(match, "judge", return_value=[]) as j:
        match.match(items, PROFILE, batch_size=10)
    assert j.call_count == 3

# ---------- report ----------
def test_reports(tmp_path):
    jobs = [{"id": "1", "type": "govt_contract", "title": "t", "post": "YP-I & <b>", "org": "ICMR", "salary": "35000",
             "last_date": FUT, "eligible": "yes", "score": 90, "reason": "fits", "how_to_apply": "post", "link": "https://x"}]
    report.write_json(jobs, str(tmp_path / "docs" / "jobs.json"))
    d = json.load(open(tmp_path / "docs" / "jobs.json"))
    assert d["jobs"][0]["org"] == "ICMR"
    pdf = tmp_path / "r.pdf"
    report.write_pdf(jobs, "TEST", str(pdf))
    assert pdf.stat().st_size > 1000

def test_sources_and_workflow_valid():
    root = os.path.join(os.path.dirname(__file__), "..")
    s = json.load(open(os.path.join(root, "sources.json")))
    for k in ("govt_contract", "govt_exam", "private_mnc", "ai_search_queries"):
        assert k in s
    wf = open(os.path.join(root, ".github", "workflows", "daily.yml")).read()
    assert "30 3 * * *" in wf and "PROFILE_JSON" in wf and "GEMINI_API_KEY" in wf

def test_failed_batches_not_marked_seen():
    items = [{"id": str(i), "type": "govt_exam", "title": "t", "link": "l"} for i in range(4)]
    calls = iter([Exception("rate"), [{"id": "2", "eligible": "yes", "last_date": FUT}]])
    def fake(batch, p):
        r = next(calls)
        if isinstance(r, Exception): raise r
        return r
    judged = set()
    with mock.patch.object(match, "judge", side_effect=fake):
        out = match.match(items, PROFILE, batch_size=2, judged=judged)
    assert judged == {"2", "3"} and [o["id"] for o in out] == ["2"]
