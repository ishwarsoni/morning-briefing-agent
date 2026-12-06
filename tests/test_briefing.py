"""Unit tests — har agent ka alag test (Phase 4).

Network nahi chahiye (fetch ko mock karte hain).
Run: python3 -m pytest tests/ -q
"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import daily_briefing as db  # noqa: E402


def _row(**kw):
    r = {
        "title": "AI jobs boom in India",
        "category": "AI News",
        "source": "The Hindu",
        "date": (datetime.now(timezone.utc) - timedelta(hours=5)).strftime("%a, %d %b %Y %H:%M:%S GMT"),
        "summary_en": "Indian graduates ke liye AI jobs badh rahi hain.",
        "why": "Tere liye kyun: Interview me kaam aayega.",
        "is_job": False,
        "link": "https://example.com/ai-jobs",
    }
    r.update(kw)
    return r


# --- Helpers ---
def test_clean_text_strips_html():
    assert db.clean_text("<p>Hello <b>world</b></p>") == "Hello world"


def test_age_days_recent():
    recent = (datetime.now(timezone.utc) - timedelta(hours=5)).strftime("%a, %d %b %Y %H:%M:%S GMT")
    assert 0 <= db.age_days(recent) < 1


def test_age_days_old():
    old = (datetime.now(timezone.utc) - timedelta(days=107)).strftime("%a, %d %b %Y %H:%M:%S GMT")
    assert db.age_days(old) > 100


def test_age_days_bad_date():
    assert db.age_days("kuch bhi") is None


# --- Guardrail ---
def test_trust_score_full_info_is_100():
    score, _ = db.trust_score(_row())
    assert score == 100


def test_trust_score_no_source_minus_30():
    score, reasons = db.trust_score(_row(source=""), "hinglish")
    assert score == 70
    assert "Source" in reasons


def test_trust_score_old_news_minus_25():
    old = (datetime.now(timezone.utc) - timedelta(days=10)).strftime("%a, %d %b %Y %H:%M:%S GMT")
    score, _ = db.trust_score(_row(date=old))
    assert score == 75


def test_trust_score_sensational_minus_30():
    score, _ = db.trust_score(_row(title="SHOCKING AI news you won't believe"))
    assert score == 70


def test_filter_fresh_drops_old():
    old = (datetime.now(timezone.utc) - timedelta(days=107)).strftime("%a, %d %b %Y %H:%M:%S GMT")
    fresh, dropped = db.filter_fresh([_row(), _row(date=old, title="Old story")])
    assert dropped == 1
    assert len(fresh) == 1
    assert fresh[0]["trust"] == 100


# --- Summarizer ---
def test_template_summary_has_why_line():
    s = db.template_summary(_row(), "hinglish")
    assert "Tere liye kyun:" in s
    assert "AI jobs" in s


def test_template_summary_english_default():
    s = db.template_summary(_row())
    assert "Why it matters for you:" in s
    assert "Tere liye kyun:" not in s


def test_template_summary_english_uses_english_why():
    s = db.template_summary(_row(), "english")
    assert "Why it matters for you: Useful for OncoLink and interviews." in s


def test_trust_score_english_reasons():
    score, reasons = db.trust_score(_row(source=""), "english")
    assert score == 70
    assert "No source" in reasons


def test_format_briefing_english():
    picked = [_row(hinglish="Line 1. Why it matters for you: useful.", trust=100)]
    text = db.format_briefing(picked, "Sun, 06 Dec 2026", "english")
    assert "Today's top stories:" in text
    assert "not a job opening" in text


def test_format_briefing_hinglish():
    picked = [_row(hinglish="Line 1. Tere liye kyun: kaam aayega.", trust=100)]
    text = db.format_briefing(picked, "Sun, 06 Dec 2026", "hinglish")
    assert "Aaj ki top stories:" in text
    assert "job opening nahi" in text


def test_config_why_en_present():
    assert db.WHY_EN["AI News"].startswith("Why it matters for you:")
    assert len(db.WHY_EN) == 13


# --- Interest order ---
def _orow(cat, trust=100, title="t"):
    return {"title": title, "category": cat, "source": "S", "date": "",
            "summary_en": "s", "why": "", "is_job": cat == "Jobs",
            "link": "", "trust": trust}


def test_order_by_interest_first_interest_first():
    rows = [_orow("Bollywood"), _orow("AI News"), _orow("Bollywood"), _orow("AI News")]
    picked = db.order_by_interest(rows, ["AI News", "Bollywood"], 4)
    assert [r["category"] for r in picked] == ["AI News", "AI News", "Bollywood", "Bollywood"]


def test_order_by_interest_quota_split():
    rows = [_orow("AI News", title=f"a{i}") for i in range(5)] + [_orow("Bollywood", title=f"b{i}") for i in range(5)]
    picked = db.order_by_interest(rows, ["AI News", "Bollywood"], 5)
    cats = [r["category"] for r in picked]
    assert cats == ["AI News", "AI News", "AI News", "Bollywood", "Bollywood"]


def test_order_by_interest_fills_leftover():
    rows = [_orow("AI News")] + [_orow("Bollywood", title=f"b{i}") for i in range(5)]
    picked = db.order_by_interest(rows, ["AI News", "Bollywood"], 5)
    assert len(picked) == 5
    assert picked[0]["category"] == "AI News"
    assert all(r["category"] == "Bollywood" for r in picked[1:])


def test_order_by_interest_trust_within_category():
    rows = [_orow("AI News", trust=60, title="low"), _orow("AI News", trust=100, title="high")]
    picked = db.order_by_interest(rows, ["AI News"], 2)
    assert picked[0]["title"] == "high"


# --- Telegram retry ---
def test_send_telegram_retries_once_then_succeeds(monkeypatch):
    calls = {"n": 0}

    class FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b'{"ok": true}'

    def fake_urlopen(req, timeout=30):
        calls["n"] += 1
        if calls["n"] == 1:
            raise ConnectionResetError("Connection reset by peer")
        return FakeResp()

    monkeypatch.setattr(db.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(db.json, "load", lambda r: {"ok": True})
    monkeypatch.setattr(db.time, "sleep", lambda s: None)
    assert db.send_telegram("tok", "123", "hello") == 1
    assert calls["n"] == 2


def test_send_telegram_gives_up_after_3_tries(monkeypatch):
    def boom(req, timeout=30):
        raise ConnectionResetError("Connection reset by peer")

    monkeypatch.setattr(db.urllib.request, "urlopen", boom)
    monkeypatch.setattr(db.time, "sleep", lambda s: None)
    try:
        db.send_telegram("tok", "123", "hello")
        assert False, "should have raised"
    except ConnectionResetError:
        pass


# --- Short links ---
def test_shorten_link_leaves_short_urls_alone():
    url = "https://example.com/short"
    assert db.shorten_link(url) == url


def test_shorten_link_uses_shortener(monkeypatch):
    long_url = "https://news.google.com/rss/articles/" + "x" * 200

    class FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b"https://v.gd/AbCdEf"

    monkeypatch.setattr(db.urllib.request, "urlopen", lambda req, timeout=8: FakeResp())
    db._LINK_CACHE.clear()
    assert db.shorten_link(long_url) == "https://v.gd/AbCdEf"


def test_shorten_link_falls_back_to_original(monkeypatch):
    long_url = "https://news.google.com/rss/articles/" + "y" * 200

    def boom(req, timeout=8):
        raise RuntimeError("shortener down")

    monkeypatch.setattr(db.urllib.request, "urlopen", boom)
    db._LINK_CACHE.clear()
    assert db.shorten_link(long_url) == long_url


# --- Config ---
def test_config_has_13_interests():
    assert len(db.RSS_FEEDS) == 13
    assert "AI News" in db.RSS_FEEDS and "Cricket" in db.RSS_FEEDS


def test_config_ai_news_has_two_queries():
    assert len(db.RSS_FEEDS["AI News"]) == 2


def test_config_why_lines_present():
    assert db.WHY_FOR_YOU["Jobs"].startswith("Tere liye kyun:")


# --- Delivery ---
def test_format_briefing_contains_titles_and_trust():
    picked = [_row(hinglish="Line 1. Tere liye kyun: kaam aayega.", trust=100)]
    text = db.format_briefing(picked, "Sun, 06 Dec 2026")
    assert "AI jobs boom" in text
    assert "Trust: 100/100" in text
    assert "Sun, 06 Dec 2026" in text


def test_whatsapp_chunks_each_under_1000():
    long_text = "\n".join(f"Line {i} " + "x" * 100 for i in range(50))
    chunks = db.whatsapp_chunks(long_text)
    assert all(len(c) <= 1000 for c in chunks)
    assert len(chunks) > 1
    assert "Line 0" in chunks[0] and "Line 49" in chunks[-1]


def test_telegram_chunks_each_under_4000():
    long_text = "\n".join(f"Line {i} " + "y" * 200 for i in range(50))
    chunks = db.telegram_chunks(long_text)
    assert all(len(c) <= 4000 for c in chunks)
    assert len(chunks) > 1


# --- Research (mocked, no network) ---
def test_fetch_all_news_dedup_and_shape(monkeypatch):
    fake = [
        {"title": "Story A", "link": "https://a.com", "published": "", "summary": "<p>A</p>", "source": "Src"},
        {"title": "Story A", "link": "https://a.com", "published": "", "summary": "<p>A</p>", "source": "Src"},
        {"title": "Story B", "link": "https://b.com", "published": "", "summary": "B", "source": ""},
    ]
    monkeypatch.setattr(db, "fetch_one_feed", lambda url: fake)
    rows, total, failed = db.fetch_all_news(["AI News", "Jobs"])
    assert total == 4  # AI News 2 feeds + Jobs 2 feeds
    assert failed == 0
    assert len(rows) == 2  # duplicate title hata di
    assert {r["title"] for r in rows} == {"Story A", "Story B"}


def test_fetch_all_news_failed_feed_does_not_crash(monkeypatch):
    def boom(url):
        raise RuntimeError("network down")
    monkeypatch.setattr(db, "fetch_one_feed", boom)
    rows, total, failed = db.fetch_all_news(["Tech"])
    assert rows == []
    assert failed == total == 1


# --- Smart size: sirf sabse important (Trust 90+), count fix nahi ---
def _imp_rows():
    return [
        _row(title="T100-A", category="AI News", trust=100),
        _row(title="T100-B", category="Jobs", trust=100),
        _row(title="T95", category="Tech", trust=95),
        _row(title="T90", category="AI News", trust=90),
        _row(title="T80", category="Jobs", trust=80),
        _row(title="T60", category="Tech", trust=60),
    ]


def test_pick_important_rows_keeps_only_high_trust():
    picked = db.pick_important_rows(_imp_rows(), max_size=10)
    assert [r["title"] for r in picked] == ["T100-A", "T100-B", "T95", "T90"]
    assert all(r["trust"] >= 90 for r in picked)


def test_pick_important_rows_caps_at_max():
    rows = [_row(title=f"T{i}", trust=100) for i in range(12)]
    assert len(db.pick_important_rows(rows, max_size=10)) == 10


def test_pick_important_rows_fills_to_min_3():
    rows = [_row(title="T100", trust=100), _row(title="T80", trust=80), _row(title="T70", trust=70),
            _row(title="T50", trust=50)]
    picked = db.pick_important_rows(rows, max_size=10)
    assert [r["title"] for r in picked] == ["T100", "T80", "T70"]


def test_pick_important_rows_empty():
    assert db.pick_important_rows([], max_size=10) == []


def _app_pick_important():
    """app.py ka pick_important — Streamlit import kiye bina, source se nikaal ke test karo."""
    import ast
    import pandas as pd
    src = Path(__file__).resolve().parent.parent.joinpath("app.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "pick_important")
    ns = {"pd": pd, "MIN_IMPORTANT_TRUST": 90, "BRIEFING_MIN": 3}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "app_pick", "exec"), ns)
    return ns["pick_important"]


def test_app_pick_important_same_rule():
    import pandas as pd
    pick = _app_pick_important()
    df = pd.DataFrame([
        {"title": "T100", "trust": 100}, {"title": "T95", "trust": 95},
        {"title": "T80", "trust": 80}, {"title": "T60", "trust": 60},
    ])
    out = pick(df, 10)
    assert list(out["title"]) == ["T100", "T95", "T80"]
    assert len(pick(df, 10)) == 3  # 2 high-trust + fill 1 = min 3
