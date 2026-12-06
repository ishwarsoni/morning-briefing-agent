"""Morning Briefing Agent — v4 Clean (Production MVP).

Kya karta hai:
  Subah ki briefing — har interest ki real news, Hinglish me, sirf 5 stories.
  4 agents + Human approval (HIL) + Trust Score + Date filter.

Agents:
  1. Research Agent    — RSS se news laata hai, duplicate hatata hai
  2. Summarizer Agent  — 2-line Hinglish summary banata hai (abhi template, aage LLM)
  3. Guardrail Agent   — Trust Score deta hai, purani news hatata hai
  4. Personalizer Agent — Jobs ko boost deke rank karta hai, sirf top 5 rakhta hai

Run:
  pip install -r requirements.txt
  streamlit run app.py

Note:
  Jobs wali news real NEWS hai, job opening nahi.
  Apply karne se pehle hamesha official site check karo.
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import pandas as pd
import streamlit as st

try:
    import feedparser
    HAS_FEEDPARSER = True
except ImportError:
    HAS_FEEDPARSER = False


# ---------------------------------------------------------------------------
# Constants — magic numbers yahan ek jagah hain, code me bikhre nahi
# ---------------------------------------------------------------------------
MAX_SUMMARY_CHARS = 220      # RSS description kitna lamba rakhen
FRESH_DAYS = 7               # Isse purani news briefing me nahi aayegi
WARNING_DAYS = 3             # Isse purani ho to Trust Score -10
CACHE_SECONDS = 1800         # 30 minute tak dobara RSS fetch nahi hoga
BRIEFING_MIN = 5
BRIEFING_MAX = 10
DEFAULT_BRIEFING_SIZE = 5
FEEDS_PER_CATEGORY = 6       # Har feed se kitni stories len


# ---------------------------------------------------------------------------
# Config — interests aur unke RSS search queries
# ---------------------------------------------------------------------------
def gn_url(query):
    """Google News RSS ka URL banao. Free hai, koi API key nahi chahiye."""
    q = urllib.parse.quote_plus(query)
    return f"https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"


RSS_FEEDS = {
    "AI News": [gn_url("artificial intelligence"), gn_url("AI agents LLM")],
    "Jobs": [gn_url("AI Engineer jobs India"), gn_url("AI internship India 2026")],
    "Tech": [gn_url("technology India")],
    "Startups": [gn_url("Indian startups funding"), gn_url("startup India")],
    "Finance": [gn_url("Indian stock market"), gn_url("finance India")],
    "Cricket": [gn_url("cricket India"), gn_url("IPL")],
    "Sports": [gn_url("sports India")],
    "Bollywood": [gn_url("Bollywood")],
    "Politics": [gn_url("India politics")],
    "World": [gn_url("world news")],
    "Science": [gn_url("science news")],
    "Health": [gn_url("health news India")],
    "Education": [gn_url("education India exams")],
}

ALL_INTERESTS = list(RSS_FEEDS.keys())

# Har category ke liye "Tere liye kyun" line — abhi template hai.
# Aage Din 8-9 me Gemini LLM se har story ki alag line banegi.
WHY_FOR_YOU = {
    "AI News": "Tere liye kyun: OncoLink aur interview me kaam aayega.",
    "Jobs": "Tere liye kyun: AI Engineer / Intern role se related news hai — opening ho to official site pe check karke apply karna.",
    "Tech": "Tere liye kyun: Roz ka tech update hai, jo kaam ko easy ya automate kar sakta hai.",
    "Startups": "Tere liye kyun: Startup me kya problem hai, aur AI se kya solve ho raha hai — yehi tera second project wala angle hai.",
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

SENSATIONAL_WORDS = ["breaking!!", "replace all", "tomorrow!!!", "shocking", "you won't believe"]


# ---------------------------------------------------------------------------
# Helpers — chhote kaam, ek function ek kaam
# ---------------------------------------------------------------------------
def clean_text(html_text):
    """HTML tags hatao, extra space hatao. Khali ho to khali string do."""
    if not html_text:
        return ""
    text = re.sub(r"<[^>]+>", " ", str(html_text))
    text = re.sub(r"\s+", " ", text).strip()
    return text


def parse_date(date_str):
    """Date string ko Timestamp banao. Samajh na aaye to NaT do, crash mat karo."""
    return pd.to_datetime(str(date_str or ""), errors="coerce", utc=True)


def age_in_days(date_str):
    """Ye news kitne din purani hai? Date na ho to None do."""
    parsed = parse_date(date_str)
    if pd.isna(parsed):
        return None
    seconds = (pd.Timestamp.now(tz="UTC") - parsed).total_seconds()
    return seconds / 86400


def source_from_link(link):
    """Link se domain nikalo, taaki source dikh sake. Na mile to Google News."""
    match = re.search(r"https?://(?:www\.)?([^/]+)", link or "")
    return match.group(1) if match else "Google News"


# ---------------------------------------------------------------------------
# Agent 1 — Research Agent: RSS se news laana
# ---------------------------------------------------------------------------
def fetch_with_stdlib(feed_url):
    """feedparser na ho to Python ke stdlib se RSS padho. Koi extra install nahi."""
    request = urllib.request.Request(feed_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=15) as response:
        root = ET.fromstring(response.read())
    rows = []
    for item in root.findall(".//item")[:FEEDS_PER_CATEGORY]:
        rows.append({
            "title": item.findtext("title") or "",
            "link": item.findtext("link") or "",
            "published": item.findtext("pubDate") or "",
            "summary": item.findtext("description") or "",
            "source": item.findtext("source") or "",
        })
    return rows


def fetch_one_feed(feed_url):
    """Ek feed se news lao — feedparser ho to wahi, nahi to stdlib."""
    if HAS_FEEDPARSER:
        feed = feedparser.parse(feed_url)
        rows = []
        for entry in feed.entries[:FEEDS_PER_CATEGORY]:
            source = entry.get("source", "")
            if isinstance(source, dict):
                source = source.get("title", "")
            rows.append({
                "title": entry.get("title", ""),
                "link": entry.get("link", ""),
                "published": entry.get("published", "") or entry.get("updated", ""),
                "summary": entry.get("summary", "") or entry.get("description", ""),
                "source": source,
            })
        return rows
    return fetch_with_stdlib(feed_url)


@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def fetch_all_news(wanted_tuple, custom=""):
    """Saari interests ki news lao. Duplicate hatao, fail feed pe ruko mat.

    Returns:
        df — stories ka DataFrame
        total_feeds — kitne feeds try kiye
        failed_feeds — kitne fail hue
    """
    wanted = list(wanted_tuple)
    rows = []
    seen_titles = set()
    failed_feeds = 0
    total_feeds = 0

    # Kaunsi categories fetch karni hain
    feeds_to_fetch = {cat: RSS_FEEDS.get(cat, []) for cat in wanted}
    if custom:
        feeds_to_fetch[custom] = [gn_url(custom)]
        if custom not in WHY_FOR_YOU:
            WHY_FOR_YOU[custom] = f"Tere liye kyun: {custom} tera apna interest hai, isliye ye news chuni hai."

    for category, urls in feeds_to_fetch.items():
        for feed_url in urls:
            total_feeds += 1
            try:
                entries = fetch_one_feed(feed_url)
            except Exception:
                failed_feeds += 1
                continue
            if not entries:
                failed_feeds += 1
            for entry in entries:
                title = (entry.get("title") or "").strip()
                if not title or title in seen_titles:
                    continue
                seen_titles.add(title)

                link = entry.get("link", "")
                source = entry.get("source", "") or source_from_link(link)
                summary = clean_text(entry.get("summary", ""))
                if len(summary) > MAX_SUMMARY_CHARS:
                    summary = summary[:MAX_SUMMARY_CHARS].rsplit(" ", 1)[0] + "..."
                if not summary:
                    summary = title

                rows.append({
                    "title": title,
                    "category": category,
                    "source": source,
                    "date": entry.get("published", ""),
                    "summary_en": summary,
                    "why_for_you": WHY_FOR_YOU.get(category, ""),
                    "is_job": "Yes" if category == "Jobs" else "No",
                    "has_source": "Yes" if source else "No",
                    "has_date": "Yes" if entry.get("published") else "No",
                    "link": link,
                })

    df = pd.DataFrame(rows)
    return df, total_feeds, failed_feeds


def filter_fresh(df, max_days=FRESH_DAYS):
    """Sirf taazi news rakho. Purani hatao aur gin ke batao kitni hati."""
    if df.empty:
        return df, 0
    dates = pd.to_datetime(df["date"], errors="coerce", utc=True)
    now = pd.Timestamp.now(tz="UTC")
    age_days = (now - dates).dt.total_seconds() / 86400
    dropped = int((age_days > max_days).sum())
    fresh = df[age_days.fillna(0) <= max_days].copy()
    return fresh, dropped


# ---------------------------------------------------------------------------
# Agent 2 — Summarizer Agent: 2-line Hinglish summary
# ---------------------------------------------------------------------------
def make_hinglish_summary(row):
    """Summary + 'Tere liye kyun' jod do. Abhi template hai, aage LLM aayega."""
    return f"{row['summary_en']} {row['why_for_you']}"


# ---------------------------------------------------------------------------
# Agent 3 — Guardrail Agent: Trust Score
# ---------------------------------------------------------------------------
def trust_score(row):
    """Trust Score 0-100 do, aur har katauti ki wajah batao.

    Rules:
      Source nahi  -> -30
      Date nahi    -> -20
      Link nahi    -> -10
      Sensational  -> -30
      3-7 din purani -> -10
      7+ din purani  -> -25
    """
    score = 100
    reasons = []

    if str(row["has_source"]).strip().lower() != "yes":
        score -= 30
        reasons.append("Source nahi hai (-30)")

    if str(row["has_date"]).strip().lower() != "yes":
        score -= 20
        reasons.append("Date nahi hai (-20)")
    else:
        age = age_in_days(row.get("date", ""))
        if age is None:
            score -= 10
            reasons.append("Date samajh nahi aayi (-10)")
        elif age > FRESH_DAYS:
            score -= 25
            reasons.append(f"Purani news hai — {int(age)} din purani (-25)")
        elif age > WARNING_DAYS:
            score -= 10
            reasons.append(f"{int(age)} din purani hai (-10)")

    if not str(row.get("link", "")).strip():
        score -= 10
        reasons.append("Original link nahi hai (-10)")

    title = str(row["title"]).lower()
    if any(word in title for word in SENSATIONAL_WORDS):
        score -= 30
        reasons.append("Sensational claim lagta hai (-30)")

    if not reasons:
        reasons.append("Source + date + link hain, claim normal hai")

    return max(score, 0), ", ".join(reasons)


# ---------------------------------------------------------------------------
# Agent 4 — Personalizer Agent: rank karo, sirf top stories rakho
# ---------------------------------------------------------------------------
def rank_stories(df, briefing_size):
    """Jobs ko +10 boost do, phir Trust Score se sort karo, top N rakho."""
    ranked = df.copy()
    ranked["rank_boost"] = ranked["is_job"].apply(lambda x: 10 if x == "Yes" else 0)
    ranked = ranked.sort_values(
        ["rank_boost", "trust"], ascending=[False, False]
    ).head(briefing_size)
    return ranked


# ---------------------------------------------------------------------------
# UI — Streamlit page
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Morning Briefing Agent", layout="centered")
st.title("Morning Briefing Agent")
st.write("Subah 7 baje wala briefing — har interest ki news, Hinglish me, sirf 5 stories. Har story 4 agents se guzarti hai, final tabhi hoti hai jab tu approve kare.")
st.caption("Production level: Real RSS daily, har interest, caching, duplicate hatana, original link. Job wali news real news hai — job opening nahi, apply se pehle official site check karo.")

# --- Input: mode, interests, custom topic, size, tasks ---
mode = st.radio(
    "News kahan se aaye?",
    ["Real News (RSS, daily)", "Sample Data (seekhne ke liye)"],
    index=0,
)

st.subheader("Tera interest chuno — har interest par news milegi")
interests = st.multiselect(
    "Kya chahiye subah? (ek se zyada chuno)",
    ALL_INTERESTS,
    default=["AI News", "Jobs", "Tech"],
)

custom_topic = st.text_input(
    "Aur koi interest? (jaise: UPSC, Crypto, IPL, Electric Vehicles — ek likho)",
    "",
    placeholder="UPSC",
).strip()

briefing_size = st.slider(
    "Briefing me kitni stories ho?", BRIEFING_MIN, BRIEFING_MAX, DEFAULT_BRIEFING_SIZE
)

tasks = st.text_area(
    "Aaj ke 3 tasks (ek line me ek)",
    "Bits AI Lab joining — Mon 7 Dec\nPortfolio push check karna\nDay 1 Python programs bhej ne hain",
    height=80,
)
task_list = [t.strip() for t in tasks.splitlines() if t.strip()]

# --- News lao ---
if mode.startswith("Real"):
    if not interests and not custom_topic:
        st.warning("Kam se kam 1 interest chuno, ya apna topic likho.")
        st.stop()
    start = time.time()
    with st.spinner("Research Agent real RSS se aaj ki news la raha hai..."):
        df, total_feeds, failed_feeds = fetch_all_news(tuple(interests), custom_topic)
    elapsed = round(time.time() - start, 1)
    if df.empty:
        st.warning("RSS se news nahi mili — internet check karo, ya Sample Data mode use karo.")
        st.stop()
    st.success(
        f"Research Agent ko {len(df)} real stories mili — "
        f"{df['source'].nunique()} sources se, {elapsed}s me. "
        f"Feeds: {total_feeds - failed_feeds}/{total_feeds} chale."
    )
    if failed_feeds:
        st.info(f"{failed_feeds} feed fail hue, baki se news aa gayi — production me ek feed fail hona normal hai, app rukta nahi.")
else:
    df = pd.read_csv("data/sample_news.csv")
    df["link"] = ""
    st.info("Sample Data mode hai — ye seekhne ke liye hai, real news nahi hai.")

# --- Agent 1: sirf chune hue interests rakho ---
def research_filter(row):
    if custom_topic and row["category"] == custom_topic:
        return True
    if row["is_job"] == "Yes":
        return "Jobs" in interests
    return row["category"] in interests

picked = df[df.apply(research_filter, axis=1)].copy()

# --- Guardrail: purani news hatao (Real mode me hi) ---
dropped_old = 0
if mode.startswith("Real") and not picked.empty:
    picked, dropped_old = filter_fresh(picked, FRESH_DAYS)
    if dropped_old:
        st.info(f"Guardrail ne {dropped_old} purani story hata di (7 din se zyada purani).")

# --- Agent 2: summary banao ---
picked["hinglish"] = picked.apply(make_hinglish_summary, axis=1)

# --- Agent 3: Trust Score lagao ---
scores = picked.apply(trust_score, axis=1)
picked["trust"] = [s[0] for s in scores]
picked["trust_reasons"] = [s[1] for s in scores]

# --- Agent 4: rank karo ---
picked = rank_stories(picked, briefing_size)

# --- Aaj ke tasks dikhao ---
st.subheader("Aaj ka plan")
for task in task_list[:3]:
    st.write("- " + task)

# --- Human approval (HIL): tu approve kare, tabhi final ---
st.subheader(f"4 agents ne ye {len(picked)} stories chuni — tu approve kare, tabhi final hoga")
approved_titles = []
approved_rows = []

for _, row in picked.iterrows():
    st.markdown(f"### {row['title']}")
    st.write(f"Category: {row['category']}")
    st.write(row["hinglish"])
    st.write(f"Source: {row['source']} | Date: {row['date'] or 'nahi di'} | Trust Score: {row['trust']}/100")
    st.write(f"Guardrail: {row['trust_reasons']}")
    if row.get("link"):
        st.link_button("Original news kholo", row["link"])
    if row["is_job"] == "Yes":
        st.warning("Ye jobs se related NEWS hai, job opening nahi — apply karne se pehle official site check karo.")
    if row["trust"] < 60:
        st.error("Low trust hai — approve karne se pehle ek baar khud check kar lo.")
    ok = st.checkbox(f"Approve: {row['title']}", key=f"approve_{row['title']}")
    if ok:
        approved_titles.append(row["title"])
        approved_rows.append(row)
    st.divider()

if st.button("Final briefing banao (sirf approved wali)"):
    if not approved_titles:
        st.warning("Koi story approve nahi ki — pehle kam se kam 1 approve karo.")
    else:
        st.subheader("Subah ki final briefing — Done for today")
        st.write(f"{len(approved_titles)} approved stories. Aaj ke tasks: {', '.join(task_list[:3])}")
        briefing_text = f"Morning Briefing — {len(approved_titles)} stories\nAaj ke tasks: {', '.join(task_list[:3])}\n\n"
        for title in approved_titles:
            st.write("- " + title)
            briefing_text += f"- {title}\n"
        for row in approved_rows:
            if row.get("link"):
                briefing_text += f"  Link: {row['link']}\n"
        st.download_button(
            "Briefing download karo (.txt)", briefing_text, file_name="morning-briefing.txt"
        )
        st.success("Yehi Human-in-the-Loop hai — agent ne suggest kiya, final tu ne kiya.")
