"""Daily Briefing Sender — Phase 3 (Din 15-20).

Subah 7 baje auto chalta hai (GitHub Actions, roz 01:30 UTC = 07:00 IST).
Kaam:
  1. Real RSS se news lao (retry 2 baar, fail ho to "news nahi mili" — sample mat dikhao)
  2. Gemini se 3-4 line Hinglish summary (key ho to, nahi to template)
  3. Guardrail: Trust Score, sirf last 7 din ki news
  4. Top 5 chun ke briefing banao
  5. Telegram pe bhejo (free), Email format + WhatsApp-ready chunks file me save karo

Secrets env se aate hain, kabhi code me nahi:
  GEMINI_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
Local pe .env file se bhi padhta hai.

Run (dry-run, bina bheje):
  python3 daily_briefing.py --dry-run

Run (Telegram pe bhejo):
  python3 daily_briefing.py --send-telegram

GitHub Actions me yehi script roz subah chalta hai.
"""
import argparse
import csv
import json
import logging
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

# --- Constants ---
MAX_SUMMARY_CHARS = 400
DEFAULT_INTERESTS = ["AI News", "Jobs", "Tech"]

try:
    import yaml  # PyYAML — requirements.txt me hai
except ImportError:
    yaml = None


logger = logging.getLogger("morning-briefing")


def setup_logging():
    """Har run ka log logs/daily_briefing.log me + screen pe."""
    os.makedirs("logs", exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.FileHandler("logs/daily_briefing.log", encoding="utf-8"),
                  logging.StreamHandler(sys.stdout)],
    )
    return logging.getLogger("morning-briefing")


def gn_url(query):
    q = urllib.parse.quote_plus(query)
    return f"https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"


# Fallback — sirf tab use hota hai jab config file ya PyYAML na mile.
# Normal case me config/interests.yaml se load hota hai.
FALLBACK_FEEDS = {
    "AI News": ["artificial intelligence", "AI agents LLM"],
    "Jobs": ["AI Engineer jobs India", "AI internship India 2026"],
    "Tech": ["technology India"],
    "Startups": ["Indian startups funding"],
    "Finance": ["Indian stock market"],
    "Cricket": ["cricket India"],
    "Sports": ["sports India"],
    "Bollywood": ["Bollywood"],
    "Politics": ["India politics"],
    "World": ["world news"],
    "Science": ["science news"],
    "Health": ["health news India"],
    "Education": ["education India exams"],
}
FALLBACK_WHY = {
    "AI News": "Tere liye kyun: OncoLink aur interview me kaam aayega.",
    "Jobs": "Tere liye kyun: AI Engineer / Intern role se related news hai — opening ho to official site pe check karke apply karna.",
    "Tech": "Tere liye kyun: Roz ka tech update hai, jo kaam ko easy ya automate kar sakta hai.",
    "Startups": "Tere liye kyun: Startup me kya problem hai, aur AI se kya solve ho raha hai.",
    "Finance": "Tere liye kyun: Market aur paise se related update hai.",
    "Cricket": "Tere liye kyun: Cricket ka update hai.",
    "Sports": "Tere liye kyun: Sports ka update hai.",
    "Bollywood": "Tere liye kyun: Entertainment ka update hai.",
    "Politics": "Tere liye kyun: India ki badi khabar hai.",
    "World": "Tere liye kyun: Duniya ki badi khabar hai.",
    "Science": "Tere liye kyun: Science ka naya update hai.",
    "Health": "Tere liye kyun: Health se related update hai.",
    "Education": "Tere liye kyun: Exams / education se related update hai.",
}
FALLBACK_WHY_EN = {
    "AI News": "Why it matters for you: Useful for OncoLink and interviews.",
    "Jobs": "Why it matters for you: Related to AI Engineer / Intern roles — if it is an opening, check the official site before applying.",
    "Tech": "Why it matters for you: A daily tech update that can make your work easier or automated.",
    "Startups": "Why it matters for you: Shows what problems startups face and what AI is solving.",
    "Finance": "Why it matters for you: An update about markets and money.",
    "Cricket": "Why it matters for you: A cricket update.",
    "Sports": "Why it matters for you: A sports update.",
    "Bollywood": "Why it matters for you: An entertainment update.",
    "Politics": "Why it matters for you: A big story from India.",
    "World": "Why it matters for you: A big story from the world.",
    "Science": "Why it matters for you: A new science update.",
    "Health": "Why it matters for you: A health-related update.",
    "Education": "Why it matters for you: An update related to exams and education.",
}
# Language: "hinglish" ya "english". CLI --language se set hota hai, default english.
LANGUAGE = "english"


def why_line(category, lang=None):
    """Category ki 'why' line us language me do."""
    lang = lang or LANGUAGE
    if lang == "english":
        return WHY_EN.get(category, "")
    return WHY_FOR_YOU.get(category, "")
FALLBACK_DEFAULTS = {
    "fresh_days": 7, "briefing_size": 10, "min_trust": 90,
    "min_briefing_size": 3, "whatsapp_chunk": 1000,
    "telegram_chunk": 4000, "gemini_model": "gemini-2.5-flash-lite",
    "gemini_fallback_model": "gemini-3.5-flash-lite",
}


def load_config():
    """config/interests.yaml padho. Na mile ya PyYAML na ho to fallback use karo.

    Returns: (feeds {category: [rss_url, ...]}, why {category: Hinglish line},
              why_en {category: English line}, defaults dict)
    """
    defaults = dict(FALLBACK_DEFAULTS)
    feeds = {cat: [gn_url(q) for q in qs] for cat, qs in FALLBACK_FEEDS.items()}
    why = dict(FALLBACK_WHY)
    why_en = dict(FALLBACK_WHY_EN)
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config", "interests.yaml")
    if yaml is None or not os.path.exists(path):
        return feeds, why, why_en, defaults
    try:
        with open(path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}
        defaults.update(cfg.get("defaults", {}) or {})
        for cat, info in (cfg.get("interests", {}) or {}).items():
            feeds[cat] = [gn_url(q) for q in info.get("queries", [])]
            why[cat] = info.get("why", "")
            why_en[cat] = info.get("why_en", "")
        return feeds, why, why_en, defaults
    except Exception:
        return feeds, why, why_en, defaults


RSS_FEEDS, WHY_FOR_YOU, WHY_EN, CONFIG = load_config()
FRESH_DAYS = int(CONFIG.get("fresh_days", 7))
DEFAULT_SIZE = int(CONFIG.get("briefing_size", 10))
MIN_TRUST = int(CONFIG.get("min_trust", 90))
MIN_SIZE = int(CONFIG.get("min_briefing_size", 3))
GEMINI_MODEL = CONFIG.get("gemini_model", "gemini-2.5-flash-lite")
GEMINI_FALLBACK_MODEL = CONFIG.get("gemini_fallback_model", "gemini-3.5-flash-lite")
WHATSAPP_CHUNK = int(CONFIG.get("whatsapp_chunk", 1000))
TELEGRAM_CHUNK = int(CONFIG.get("telegram_chunk", 4000))

SENSATIONAL = ["breaking!!", "replace all", "tomorrow!!!", "shocking", "you won't believe"]


# --- Helpers ---
def load_env_file():
    if not os.path.exists(".env"):
        return
    try:
        with open(".env", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())
    except Exception:
        pass


def clean_text(html_text):
    if not html_text:
        return ""
    text = re.sub(r"<[^>]+>", " ", str(html_text))
    return re.sub(r"\s+", " ", text).strip()


def parse_date(date_str):
    """Date string ko datetime banao. Samajh na aaye to None do."""
    from email.utils import parsedate_to_datetime
    try:
        return parsedate_to_datetime(str(date_str or ""))
    except Exception:
        return None


def age_days(date_str):
    parsed = parse_date(date_str)
    if not parsed:
        return None
    now = datetime.now(parsed.tzinfo) if parsed.tzinfo else datetime.now()
    return (now - parsed).total_seconds() / 86400


# --- Research Agent ---
def fetch_one_feed(feed_url):
    req = urllib.request.Request(feed_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        root = ET.fromstring(r.read())
    out = []
    for item in root.findall(".//item")[:6]:
        out.append({
            "title": item.findtext("title") or "",
            "link": item.findtext("link") or "",
            "published": item.findtext("pubDate") or "",
            "summary": item.findtext("description") or "",
            "source": item.findtext("source") or "",
        })
    return out


def fetch_one_feed_retry(feed_url):
    """Ek feed lao, 2 baar retry ke saath. Fail ho to khaali list do."""
    for attempt in range(3):  # pehli try + 2 retry
        try:
            return fetch_one_feed(feed_url), False
        except Exception:
            if attempt == 2:
                return [], True
            time.sleep(2)
    return [], True


def fetch_all_news(interests, custom=""):
    """RSS se news lao — saare feeds ek saath (parallel), taaki 13 interests bhi fast aayein.

    Har feed pe 2 baar retry karo. Fail feed pe ruko mat.
    Returns: (rows, total_feeds, failed_feeds)
    """
    feeds = {cat: RSS_FEEDS.get(cat, []) for cat in interests}
    if custom:
        feeds[custom] = [gn_url(custom)]
    jobs = [(category, url) for category, urls in feeds.items() for url in urls]
    total = len(jobs)
    rows, seen, failed = [], set(), 0
    with ThreadPoolExecutor(max_workers=8) as pool:
        future_map = {pool.submit(fetch_one_feed_retry, url): (cat, url) for cat, url in jobs}
        for future in as_completed(future_map):
            category, _url = future_map[future]
            entries, is_failed = future.result()
            if is_failed:
                failed += 1
            for entry in entries:
                title = (entry.get("title") or "").strip()
                if not title or title in seen:
                    continue
                seen.add(title)
                link = entry.get("link", "")
                m = re.search(r"https?://(?:www\.)?([^/]+)", link or "")
                source = entry.get("source", "") or (m.group(1) if m else "Google News")
                summary = clean_text(entry.get("summary", ""))
                if len(summary) > MAX_SUMMARY_CHARS:
                    summary = summary[:MAX_SUMMARY_CHARS].rsplit(" ", 1)[0] + "..."
                rows.append({
                    "title": title, "category": category, "source": source,
                    "date": entry.get("published", ""), "summary_en": summary or title,
                    "why": why_line(category),
                    "is_job": category == "Jobs", "link": link,
                })
    return rows, total, failed


# --- Guardrail ---
def filter_fresh(rows, lang=None):
    """Sirf last 7 din ki news rakho, Trust Score lagao.

    Returns: (fresh_rows, dropped_count)
    """
    fresh, dropped = [], 0
    for row in rows:
        age = age_days(row["date"])
        if age is not None and age > FRESH_DAYS:
            dropped += 1
            continue
        score, reasons = trust_score(row, lang)
        row["trust"] = score
        row["trust_reasons"] = reasons
        fresh.append(row)
    return fresh, dropped


def trust_score(row, lang=None):
    lang = lang or LANGUAGE
    en = lang == "english"
    score, reasons = 100, []
    if not row["source"]:
        score -= 30
        reasons.append("No source (-30)" if en else "Source nahi hai (-30)")
    if not row["date"]:
        score -= 20
        reasons.append("No date (-20)" if en else "Date nahi hai (-20)")
    else:
        age = age_days(row["date"])
        if age is None:
            score -= 10
            reasons.append("Date not understood (-10)" if en else "Date samajh nahi aayi (-10)")
        elif age > FRESH_DAYS:
            score -= 25
            reasons.append(f"Old news — {int(age)} days old (-25)" if en else f"Purani news hai — {int(age)} din purani (-25)")
        elif age > 3:
            score -= 10
            reasons.append(f"{int(age)} days old (-10)" if en else f"{int(age)} din purani hai (-10)")
    if not row["link"]:
        score -= 10
        reasons.append("No original link (-10)" if en else "Original link nahi hai (-10)")
    if any(w in row["title"].lower() for w in SENSATIONAL):
        score -= 30
        reasons.append("Looks like a sensational claim (-30)" if en else "Sensational claim lagta hai (-30)")
    if not reasons:
        reasons.append("Source + date + link present, claim looks normal" if en else "Source + date + link hain, claim normal hai")
    return max(score, 0), ", ".join(reasons)


# --- Summarizer ---
def template_summary(row, lang=None):
    lang = lang or LANGUAGE
    why = row.get("why", "") if lang == "hinglish" else why_line(row.get("category", ""), "english")
    return f"{row['summary_en']} {why}"


def gemini_summarize(title, summary_en, category, api_key, lang=None):
    if not api_key:
        return None, 0, 0
    lang = lang or LANGUAGE
    if lang == "english":
        prompt = (
            "Summarize this news in 3-4 lines in simple English. "
            "Lines 1-2: what happened, with key details (include numbers/dates if any). "
            "Last 1-2 lines: start EXACTLY with 'Why it matters for you: ' and write why it matters "
            f"for an AI Engineer Intern interested in {category}. "
            "Do not invent anything, use only the given info.\n\n"
            f"Title: {title}\nSummary: {summary_en}"
        )
    else:
        prompt = (
            "Is news ko 3-4 lines me easy Hinglish me summarize karo. "
            "Lines 1-2: kya hua, detail ke saath (number/date ho to likho). "
            "Aakhri 1-2 lines: EXACTLY 'Tere liye kyun: ' se shuru karo, aur ek "
            f"{category} me interested AI Engineer Intern ke liye kyun kaam ki hai, ye likho. "
            "Jhooth mat likho, sirf di hui info use karo.\n\n"
            f"Title: {title}\nSummary: {summary_en}"
        )
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 350},
    }).encode()
    for model in [GEMINI_MODEL, GEMINI_FALLBACK_MODEL]:
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            data=payload, headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                data = json.load(r)
                text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                usage = data.get("usageMetadata", {})
                return text, int(usage.get("promptTokenCount", 0)), int(usage.get("candidatesTokenCount", 0))
        except Exception:
            continue
    return None, 0, 0


# --- Ordering: interests ke order me stories ---
def order_by_interest(rows, interests, size):
    """Rows ko interests ke order me lagao — pehle interest ki news pehle.

    Har interest ko size ka hissa milta hai (pehle interests ko extra jab
    divide na ho), har interest ke andar Trust Score se sort. Koi interest
    kam stories de to bachi jagah dusre interests se bhar do.
    """
    if not rows:
        return []
    order = {c: i for i, c in enumerate(interests)}
    ranked = sorted(rows, key=lambda r: (order.get(r["category"], 99), -r.get("trust", 0)))
    cats = [c for c in interests if any(r["category"] == c for r in ranked)]
    if not cats:
        return ranked[:size]
    base, extra = divmod(size, len(cats))
    picked, used = [], set()
    for i, cat in enumerate(cats):
        quota = base + (1 if i < extra else 0)
        for row in ranked:
            if quota == 0:
                break
            if row["category"] == cat and id(row) not in used:
                picked.append(row)
                used.add(id(row))
                quota -= 1
    if len(picked) < size:
        for row in ranked:
            if len(picked) >= size:
                break
            if id(row) not in used:
                picked.append(row)
                used.add(id(row))
    return picked


def pick_important_rows(rows, max_size, min_trust=90, min_count=3):
    """Sirf sabse important stories — count fix nahi, Trust se tay hoga.

    Trust >= min_trust wali sab rakho (max_size tak). Agar aisi kam milen to
    min_count tak best Trust wali se bhar do. Order wahi rehta hai jo
    order_by_interest ne diya (interest order, phir Trust).
    """
    if not rows:
        return []
    keep = [r for r in rows if r.get("trust", 0) >= min_trust][:max_size]
    if len(keep) >= min_count:
        return keep
    used = {id(r) for r in keep}
    rest = sorted((r for r in rows if id(r) not in used), key=lambda r: -r.get("trust", 0))
    keep.extend(rest[:min_count - len(keep)])
    return keep


# --- Delivery ---
_LINK_CACHE = {}


def shorten_link(url):
    """Lambi link ko chhota karo — pehle v.gd, phir tinyurl, dono free, koi key nahi.

    Chhoti link (80 chars ya kam) ko waise hi rehne do. Shortener fail ho to
    original link wapas do — briefing kabhi link ke bina nahi rukegi.
    """
    if not url or len(url) <= 80:
        return url
    if url in _LINK_CACHE:
        return _LINK_CACHE[url]
    short = url
    for api in [
        "https://v.gd/create.php?format=simple&url=" + urllib.parse.quote(url, safe=""),
        "https://tinyurl.com/api-create.php?url=" + urllib.parse.quote(url, safe=""),
    ]:
        try:
            req = urllib.request.Request(api, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as r:
                candidate = r.read().decode().strip()
            if candidate.startswith("http") and len(candidate) < len(url):
                short = candidate
                break
        except Exception:
            continue
    _LINK_CACHE[url] = short
    return short


def format_briefing(picked, date_str, lang=None):
    lang = lang or LANGUAGE
    en = lang == "english"
    lines = [f"☀️ Morning Briefing — {date_str}", "",
             "Today's top stories:" if en else "Aaj ki top stories:", ""]
    for i, row in enumerate(picked, 1):
        lines.append(f"{i}. {row['title']}")
        lines.append(f"   {row['hinglish']}")
        lines.append(f"   Source: {row['source']} | Trust: {row['trust']}/100")
        if row["link"]:
            lines.append(f"   Link: {row['link']}")
        lines.append("")
    lines.append("This is jobs-related news, not a job opening — check the official site before applying." if en
                 else "Jobs wali news hai, job opening nahi — apply se pehle official site check karo.")
    return "\n".join(lines)


def whatsapp_chunks(text, size=WHATSAPP_CHUNK):
    """Briefing ko 1000-char ke tukdo me baanto — WhatsApp pe copy-paste karne ke liye."""
    chunks, current = [], ""
    for line in text.split("\n"):
        if len(current) + len(line) + 1 > size and current:
            chunks.append(current.strip())
            current = ""
        current += line + "\n"
    if current.strip():
        chunks.append(current.strip())
    return chunks


def telegram_chunks(text, size=None):
    """Telegram ek message me max 4096 chars leta hai — briefing ko line-wise tukdo me baanto."""
    size = size or TELEGRAM_CHUNK
    chunks, current = [], ""
    for line in text.split("\n"):
        if len(current) + len(line) + 1 > size and current:
            chunks.append(current.strip())
            current = ""
        current += line + "\n"
    if current.strip():
        chunks.append(current.strip())
    return chunks


def send_telegram(token, chat_id, text):
    """Telegram Bot API se message bhejo — lambi briefing ho to tukdo me bhejo.

    Har chunk 3 baar try karo (5s gap) — network ek baar reset ho to bhi
    briefing rukegi nahi. Token/chat galat ho to error do, crash mat karo.
    Returns: kitne parts bheje.
    """
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    sent = 0
    for chunk in telegram_chunks(text):
        payload = json.dumps({"chat_id": chat_id, "text": chunk}).encode()
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        last_err = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    json.load(r)
                last_err = None
                break
            except Exception as e:
                last_err = e
                logger.warning("Telegram chunk try %s fail: %s", attempt + 1, e)
                time.sleep(5)
        if last_err is not None:
            raise last_err
        sent += 1
        time.sleep(1)  # Telegram rate limit se bachne ke liye 1 second rukho
    return sent


def log_run(stories, seconds, llm_calls, in_tok, out_tok):
    try:
        os.makedirs("logs", exist_ok=True)
        path = "logs/briefing_log.csv"
        header = not os.path.exists(path)
        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if header:
                w.writerow(["date", "stories", "seconds", "llm_calls", "input_tokens", "output_tokens", "cost_inr_estimate"])
            cost = round(((in_tok * 0.30 + out_tok * 2.50) / 1_000_000) * 88, 4)
            w.writerow([time.strftime("%Y-%m-%d %H:%M"), stories, round(seconds, 1), llm_calls, in_tok, out_tok, cost])
    except Exception:
        pass


def main():
    logger = setup_logging()
    parser = argparse.ArgumentParser(description="Morning Briefing — daily sender (Phase 3+4)")
    parser.add_argument("--interests", default=",".join(DEFAULT_INTERESTS), help="Comma-separated interests")
    parser.add_argument("--custom", default="", help="Custom topic, jaise UPSC")
    parser.add_argument("--language", default="english", choices=["hinglish", "english"],
                        help="Briefing ki language — Hinglish pehle option hai, default English hai")
    parser.add_argument("--size", type=int, default=DEFAULT_SIZE,
                        help="Zyada se zyada kitni stories (default 10) — sirf Trust 90+ wali aayengi, kam se kam 3")
    parser.add_argument("--dry-run", action="store_true", help="Sirf print karo, Telegram pe mat bhejo")
    parser.add_argument("--send-telegram", action="store_true", help="Telegram pe bhejo")
    parser.add_argument("--output", default="morning-briefing.txt", help="Briefing txt file ka naam")
    args = parser.parse_args()

    load_env_file()
    global LANGUAGE
    LANGUAGE = args.language
    start = time.time()
    interests = [s.strip() for s in args.interests.split(",") if s.strip()]
    logger.info("Run shuru — language: %s, interests: %s, custom: %s", LANGUAGE, interests, args.custom or "-")

    rows, total, failed = fetch_all_news(interests, args.custom)
    logger.info("Fetch: %s stories, %s/%s feeds ok, %s fail", len(rows), total - failed, total, failed)
    if not rows:
        print("Aaj news nahi mili, dobara try karo — sample news nahi dikha rahe.")
        sys.exit(1)
    print(f"Research: {len(rows)} stories, {total - failed}/{total} feeds chale.")

    # Guardrail + date filter
    fresh, dropped = filter_fresh(rows)
    if dropped:
        print(f"Guardrail ne {dropped} purani story hata di.")
    logger.info("Guardrail: %s purani hati, %s taazi bachi", dropped, len(fresh))
    if not fresh:
        print("Taazi news nahi mili — aaj briefing nahi banegi.")
        sys.exit(1)

    # Order: interests ke order me (pehle interest ki news pehle),
    # phir sirf sabse important rakho — count fix nahi, Trust se tay hoga
    all_interests = interests + ([args.custom] if args.custom else [])
    picked = order_by_interest(fresh, all_interests, args.size)
    before = len(picked)
    picked = pick_important_rows(picked, args.size, MIN_TRUST, MIN_SIZE)
    print(f"Most important: {len(picked)} stories (Trust {MIN_TRUST}+, max {args.size}, {before} me se)")
    logger.info("Important pick: %s/%s stories (Trust %s+)", len(picked), before, MIN_TRUST)

    # Links chhote karo — Google News ki link 500+ chars ki hoti hai
    shortened = 0
    for row in picked:
        new_link = shorten_link(row["link"])
        if new_link != row["link"]:
            row["link_long"] = row["link"]
            row["link"] = new_link
            shortened += 1
    if shortened:
        print(f"Links short kiye: {shortened}/{len(picked)}")
        logger.info("Links shortened: %s/%s", shortened, len(picked))

    # Summarize: Gemini ho to, nahi to template
    api_key = os.environ.get("GEMINI_API_KEY", "")
    llm_calls = in_tok = out_tok = llm_failed = 0
    for row in picked:
        row["hinglish"] = template_summary(row)
        row["summary_source"] = "template"
        if api_key:
            text, i, o = gemini_summarize(row["title"], row["summary_en"], row["category"], api_key)
            if text:
                row["hinglish"] = text
                row["summary_source"] = "gemini"
                llm_calls += 1
                in_tok += i
                out_tok += o
            else:
                llm_failed += 1
    print(f"Gemini: {llm_calls} summary, {llm_failed} fail (template use hua).")

    date_str = time.strftime("%a, %d %b %Y")
    briefing = format_briefing(picked, date_str)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(briefing)
    print(f"Briefing saved: {args.output}")

    chunks = whatsapp_chunks(briefing)
    with open("morning-briefing-whatsapp.txt", "w", encoding="utf-8") as f:
        for i, chunk in enumerate(chunks, 1):
            f.write(f"--- WhatsApp part {i}/{len(chunks)} ---\n{chunk}\n\n")
    print(f"WhatsApp-ready: {len(chunks)} parts, morning-briefing-whatsapp.txt me.")

    print("\n" + briefing + "\n")

    if args.send_telegram and not args.dry_run:
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
        chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
        if not token or not chat_id:
            print("TELEGRAM_BOT_TOKEN ya TELEGRAM_CHAT_ID nahi mila — Telegram pe nahi bheja.")
            sys.exit(2)
        try:
            parts = send_telegram(token, chat_id, briefing)
            print(f"Telegram pe bhej diya ({parts} parts me).")
        except Exception as e:
            print(f"Telegram fail hua: {e}")
            try:
                print("Detail:", e.read().decode()[:300])
            except Exception:
                pass
            sys.exit(3)

    log_run(len(picked), time.time() - start, llm_calls, in_tok, out_tok)
    logger.info("Done — %s stories, %s LLM calls, %s sec", len(picked), llm_calls, round(time.time() - start, 1))
    print(f"Done in {round(time.time() - start, 1)}s.")


if __name__ == "__main__":
    main()
