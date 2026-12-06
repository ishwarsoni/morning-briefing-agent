"""Morning Briefing Agent — v5 (Phase 2: Gemini LLM + Eval + LLMOps).

What it does:
  A 7 AM briefing — real news for every interest, in English or Hinglish,
  only the most important stories (3-10, ranked by Trust Score, never a fixed count).
  4 agents + Human approval (HIL) + Trust Score + Date filter.

Agents:
  1. Research Agent    — fetches news from RSS, removes duplicates
  2. Summarizer Agent  — 2-line summary, Gemini LLM (key available),
                          template fallback otherwise — the app never crashes
  3. Guardrail Agent   — assigns a Trust Score, drops old news
  4. Personalizer Agent — ranks by your interest order, keeps only Trust 90+ stories (3-10)

LLM model: gemini-2.5-flash-lite (tested, works).
  gemini-2.5-flash is not available to new users, so lite is used.
  Fallback model: gemini-3.5-flash-lite.
  Key source: st.secrets on Streamlit Cloud, .env file locally.
  The key never appears in code or GitHub.

Run:
  pip install -r requirements.txt
  streamlit run app.py

Note:
  Job news is real NEWS, not a job opening.
  Always check the official site before applying.
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import json
import os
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
BRIEFING_MIN = 3            # Kam se kam 3 stories — khali briefing nahi
BRIEFING_MAX = 10           # Zyada se zyada 10 — sirf sabse important
DEFAULT_MAX_BRIEFING = 10   # Default: 10 tak, jitni important milen
MIN_IMPORTANT_TRUST = 90    # Isse kam Trust wali story "most important" nahi
FEEDS_PER_CATEGORY = 6       # Har feed se kitni stories len

# Phase 2 — Gemini LLM (Din 8-9)
GEMINI_MODEL = "gemini-2.5-flash-lite"          # Test kiya: kaam karta hai
GEMINI_FALLBACK_MODEL = "gemini-3.5-flash-lite"  # Pehla fail ho to ye try karo
GEMINI_INPUT_USD_PER_M = 0.30   # Estimate ke liye upper-bound rate
GEMINI_OUTPUT_USD_PER_M = 2.50  # Free tier me asli kharcha ₹0 hai
USD_TO_INR = 88
LOG_FILE = "logs/briefing_log.csv"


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

# English wali "Why it matters for you" line — user ko news English me chahiye.
WHY_FOR_YOU_EN = {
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
            WHY_FOR_YOU_EN[custom] = f"Why it matters for you: {custom} is your own interest, that is why this story was picked."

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
                    "why_for_you_en": WHY_FOR_YOU_EN.get(category, ""),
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
# Agent 2 — Summarizer Agent: 2-line summary (Hinglish ya English)
# ---------------------------------------------------------------------------
def make_summary(row, language="english"):
    """Template summary: Summary + 'why' line jod do. LLM fail ho to yehi use hota hai."""
    if language == "english":
        why = row.get("why_for_you_en", "") if hasattr(row, "get") else row["why_for_you_en"]
        if not why:
            why = "Why it matters for you: This story matches your interest."
    else:
        why = row.get("why_for_you", "") if hasattr(row, "get") else row["why_for_you"]
    return f"{row['summary_en']} {why}"


def make_hinglish_summary(row):
    """Purana naam — Hinglish template summary (backward compat)."""
    return make_summary(row, "hinglish")


def load_env_file():
    """Local .env file se key padho (agar ho). Koi nayi library nahi chahiye.

    .env file git me nahi jati (.gitignore me hai), isliye key safe rehti hai.
    """
    env_path = ".env"
    if not os.path.exists(env_path):
        return
    try:
        with open(env_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())
    except Exception:
        pass


def get_gemini_key():
    """Key kahan se aayegi, order me: Streamlit secrets, phir .env, phir environment.

    Key kabhi code me hardcoded nahi hoti.
    """
    load_env_file()
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
        if key:
            return str(key)
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "")


def gemini_summarize(title, summary_en, category, api_key, language="english"):
    """Gemini se 2-line summary banao — Hinglish ya English, language ke hisab se.

    Returns: (text, input_tokens, output_tokens) — fail ho to (None, 0, 0).
    Model pehle gemini-2.5-flash-lite, fail ho to gemini-3.5-flash-lite try karo.
    """
    if not api_key:
        return None, 0, 0
    if language == "english":
        prompt = (
            f"Summarize this news in EXACTLY 2 lines in simple English. "
            f"Line 1: what happened (include numbers/dates if any). "
            f"Line 2: start EXACTLY with 'Why it matters for you: ' and write why it matters "
            f"for an AI Engineer Intern interested in {category}. "
            f"Do not invent anything, use only the given info.\n\n"
            f"Title: {title}\nSummary: {summary_en}"
        )
    else:
        prompt = (
            f"Is news ko EXACTLY 2 lines me easy Hinglish me summarize karo. "
            f"Line 1: kya hua (number/date ho to likho). "
            f"Line 2: EXACTLY 'Tere liye kyun: ' se shuru karo, aur ek {category} me interested "
            f"AI Engineer Intern ke liye kyun kaam ki hai, ye likho. "
            f"Jhooth mat likho, sirf di hui info use karo.\n\n"
            f"Title: {title}\nSummary: {summary_en}"
        )
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 200},
    }).encode()
    for model in [GEMINI_MODEL, GEMINI_FALLBACK_MODEL]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        request = urllib.request.Request(
            url, data=payload,
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                data = json.load(response)
                text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                usage = data.get("usageMetadata", {})
                return text, int(usage.get("promptTokenCount", 0)), int(usage.get("candidatesTokenCount", 0))
        except Exception:
            continue
    return None, 0, 0


@st.cache_data(ttl=86400, show_spinner=False)
def short_link(url):
    """Lambi link ko chhota karo — pehle v.gd, phir tinyurl, dono free, koi key nahi.

    Chhoti link waise hi rehti hai, shortener fail ho to original link wapas.
    1 din ke liye cache hoti hai, taaki har click pe dobara na bane.
    """
    if not url or len(url) <= 80:
        return url
    for api in [
        "https://v.gd/create.php?format=simple&url=" + urllib.parse.quote(url, safe=""),
        "https://tinyurl.com/api-create.php?url=" + urllib.parse.quote(url, safe=""),
    ]:
        try:
            request = urllib.request.Request(api, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(request, timeout=8) as response:
                candidate = response.read().decode().strip()
            if candidate.startswith("http") and len(candidate) < len(url):
                return candidate
        except Exception:
            continue
    return url


def estimate_cost_inr(input_tokens, output_tokens):
    """Paid rate se estimate nikalo. Free tier me asli kharcha ₹0 hai — ye sirf estimate hai."""
    usd = (input_tokens * GEMINI_INPUT_USD_PER_M + output_tokens * GEMINI_OUTPUT_USD_PER_M) / 1_000_000
    return round(usd * USD_TO_INR, 4)


def log_briefing(stories, seconds, llm_calls, input_tokens, output_tokens):
    """Har briefing ka log rakho — LLMOps dashboard isi se banta hai."""
    try:
        os.makedirs("logs", exist_ok=True)
        row = {
            "date": time.strftime("%Y-%m-%d %H:%M"),
            "stories": stories,
            "seconds": round(seconds, 1),
            "llm_calls": llm_calls,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost_inr_estimate": estimate_cost_inr(input_tokens, output_tokens),
        }
        df_log = pd.DataFrame([row])
        header = not os.path.exists(LOG_FILE)
        df_log.to_csv(LOG_FILE, mode="a", header=header, index=False)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Agent 3 — Guardrail Agent: Trust Score
# ---------------------------------------------------------------------------
def trust_score(row, language="hinglish"):
    """Trust Score 0-100 do, aur har katauti ki wajah batao.

    Rules:
      Source nahi  -> -30
      Date nahi    -> -20
      Link nahi    -> -10
      Sensational  -> -30
      3-7 din purani -> -10
      7+ din purani  -> -25
    Reasons UI language me aate hain (English default UI ke liye English).
    """
    score = 100
    reasons = []
    en = language == "english"

    if str(row["has_source"]).strip().lower() != "yes":
        score -= 30
        reasons.append("No source (-30)" if en else "Source nahi hai (-30)")

    if str(row["has_date"]).strip().lower() != "yes":
        score -= 20
        reasons.append("No date (-20)" if en else "Date nahi hai (-20)")
    else:
        age = age_in_days(row.get("date", ""))
        if age is None:
            score -= 10
            reasons.append("Date not understood (-10)" if en else "Date samajh nahi aayi (-10)")
        elif age > FRESH_DAYS:
            score -= 25
            reasons.append(f"Old news — {int(age)} days old (-25)" if en else f"Purani news hai — {int(age)} din purani (-25)")
        elif age > WARNING_DAYS:
            score -= 10
            reasons.append(f"{int(age)} days old (-10)" if en else f"{int(age)} din purani hai (-10)")

    if not str(row.get("link", "")).strip():
        score -= 10
        reasons.append("No original link (-10)" if en else "Original link nahi hai (-10)")

    title = str(row["title"]).lower()
    if any(word in title for word in SENSATIONAL_WORDS):
        score -= 30
        reasons.append("Looks like a sensational claim (-30)" if en else "Sensational claim lagta hai (-30)")

    if not reasons:
        reasons.append("Source + date + link present, claim looks normal" if en else "Source + date + link hain, claim normal hai")

    return max(score, 0), ", ".join(reasons)


# ---------------------------------------------------------------------------
# Agent 4 — Personalizer Agent: rank karo, sirf top stories rakho
# ---------------------------------------------------------------------------
def rank_stories(df, briefing_size, category_order=None):
    """Tune jis order me interests chune, usi order me news do.

    Har category ko briefing_size ka hissa milta hai (pehli categories ko
    extra jab divide na ho), har category ke andar Trust Score se sort.
    Koi category kam stories de to bachi jagah dusri categories se bhar do.
    category_order na ho to purana behaviour: Jobs boost + Trust sort.
    """
    if df.empty:
        return df
    if not category_order:
        ranked = df.copy()
        ranked["rank_boost"] = ranked["is_job"].apply(lambda x: 10 if x == "Yes" else 0)
        return ranked.sort_values(["rank_boost", "trust"], ascending=[False, False]).head(briefing_size)
    ranked = df.copy()
    order = {c: i for i, c in enumerate(category_order)}
    ranked["cat_order"] = ranked["category"].map(order).fillna(99)
    ranked = ranked.sort_values(["cat_order", "trust"], ascending=[True, False])
    cats = [c for c in category_order if c in set(ranked["category"])]
    if not cats:
        return ranked.head(briefing_size)
    base, extra = divmod(briefing_size, len(cats))
    picked_parts, used_idx = [], set()
    for i, cat in enumerate(cats):
        quota = base + (1 if i < extra else 0)
        part = ranked[ranked["category"] == cat].head(quota)
        picked_parts.append(part)
        used_idx.update(part.index.tolist())
    # Bachi jagah bharo — category order me, jo stories bachi hain unse
    total = sum(len(p) for p in picked_parts)
    if total < briefing_size:
        rest = ranked[~ranked.index.isin(used_idx)].head(briefing_size - total)
        picked_parts.append(rest)
    return pd.concat(picked_parts) if picked_parts else ranked.head(0)


def pick_important(df, max_size, min_trust=MIN_IMPORTANT_TRUST, min_count=BRIEFING_MIN):
    """Sirf sabse important stories rakho — count fix nahi, Trust se tay hoga.

    Trust >= min_trust wali sab rakho (max_size tak). Agar aisi kam milen to
    min_count tak best Trust wali se bhar do. Order wahi rehta hai jo
    rank_stories ne diya (interest order, phir Trust).
    """
    if df.empty:
        return df
    keep = df[df["trust"] >= min_trust].head(max_size)
    if len(keep) >= min_count:
        return keep
    rest = df[~df.index.isin(keep.index)].sort_values("trust", ascending=False)
    fill = rest.head(min_count - len(keep))
    return pd.concat([keep, fill])


# ---------------------------------------------------------------------------
# UI — Streamlit page
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Morning Briefing Agent", layout="centered")
# Mobile-friendly CSS: chhoti screen par headings chhote, side padding kam,
# buttons ko ungli se dabane layak (min 44px). Desktop par kuch nahi badalta.
st.markdown("""
<style>
@media (max-width: 768px) {
  h1 { font-size: 1.7rem !important; line-height: 1.25 !important; }
  h2 { font-size: 1.35rem !important; }
  h3 { font-size: 1.1rem !important; line-height: 1.35 !important; }
  .block-container { padding-left: 1rem !important; padding-right: 1rem !important; }
  div[data-testid="stButton"] > button { min-height: 44px; }
  div[data-testid="stDownloadButton"] > button { min-height: 44px; }
  /* Streamlit mobile par har column ko min-width: 100% dekar stack kar deta hai
     (interest list me naam ek line, ❌ neeche) — usko hatao, columns side by side rahein. */
  div[data-testid="stColumn"] { min-width: 0 !important; }
}
</style>
""", unsafe_allow_html=True)
st.title("Morning Briefing Agent")
st.write("Your 7 AM briefing — news for every interest, in English or Hinglish, with only the most important stories (3 to 10, ranked by Trust Score, never a fixed 5). Every story passes through 4 agents and becomes final only when you approve it.")
st.caption("Production grade: live RSS every day, all interests, caching, duplicates removed, original source linked. Job news is real news, not a job opening — always check the official site before applying.")

# --- Input: language, interests, custom topic, size ---
# News hamesha Real News (live RSS) se aati hai — Sample Data ka option hataya
# (user: sirf real news chahiye, sample ka koi matlab nahi).

# Language: Hinglish pehle option hai, default English hai (user ko news English me chahiye).
language_choice = st.selectbox(
    "Briefing language",
    ["Hinglish", "English"],
    index=1,
)
language = "hinglish" if language_choice == "Hinglish" else "english"

st.subheader("Choose your interests — stories appear in the order you pick them")
if "ordered_interests" not in st.session_state:
    st.session_state.ordered_interests = ["AI News", "Jobs", "Tech"]
remaining = [c for c in ALL_INTERESTS if c not in st.session_state.ordered_interests]
if remaining:
    col_add, col_btn = st.columns([3, 1])
    with col_add:
        to_add = st.selectbox("Add category", remaining, label_visibility="collapsed")
    with col_btn:
        if st.button("➕ Add"):
            st.session_state.ordered_interests.append(to_add)
            st.rerun()
else:
    st.info("All 13 categories selected — none left.")
# Order dikhao + hatao — mobile par 3 column dab jaate the, isliye 2 column:
# number naam ke saath hi likha hai, ❌ alag column me.
for i, cat in enumerate(list(st.session_state.ordered_interests)):
    col_name, col_x = st.columns([6, 1])
    with col_name:
        st.write(f"{i + 1}. {cat}")
    with col_x:
        if st.button("❌", key=f"rm_{cat}"):
            st.session_state.ordered_interests.remove(cat)
            st.rerun()
interests = list(st.session_state.ordered_interests)

custom_topic = st.text_input(
    "Any other interest? (e.g. UPSC, Crypto, IPL, Electric Vehicles — one only)",
    "",
    placeholder="UPSC",
).strip()

max_briefing = st.slider(
    "Maximum stories? (only the most important, Trust 90+)",
    BRIEFING_MIN, BRIEFING_MAX, DEFAULT_MAX_BRIEFING,
)

# Phase 2 — LLM on/off. Key na ho to bhi app chalega, template use hoga.
gemini_key = get_gemini_key()
use_llm = st.checkbox(
    "Use LLM summaries (Gemini — template fallback if no key)",
    value=True,
    help="The key comes from Streamlit secrets or a local .env file. Falls back to template if it fails.",
)
if use_llm and not gemini_key:
    st.info("No Gemini key found — template summaries will be used. Add the key to .env or Streamlit secrets.")

# --- News lao: hamesha live RSS se ---
if not interests and not custom_topic:
    st.warning("Pick at least 1 interest, or enter your own topic.")
    st.stop()
start = time.time()
with st.spinner("Research Agent is fetching today's news from live RSS..."):
    df, total_feeds, failed_feeds = fetch_all_news(tuple(interests), custom_topic)
elapsed = round(time.time() - start, 1)
if df.empty:
    st.warning("No news from RSS — check your internet connection.")
    st.stop()
st.success(
    f"Research Agent found {len(df)} real stories — "
    f"from {df['source'].nunique()} sources, in {elapsed}s. "
    f"Feeds: {total_feeds - failed_feeds}/{total_feeds} working."
)
if failed_feeds:
    st.info(f"{failed_feeds} feeds failed, the rest delivered news — a failed feed is normal in production, the app keeps running.")

# --- Agent 1: sirf chune hue interests rakho ---
def research_filter(row):
    if custom_topic and row["category"] == custom_topic:
        return True
    if row["is_job"] == "Yes":
        return "Jobs" in interests
    return row["category"] in interests

picked = df[df.apply(research_filter, axis=1)].copy()

# --- Guardrail: purani news hatao ---
dropped_old = 0
if not picked.empty:
    picked, dropped_old = filter_fresh(picked, FRESH_DAYS)
    if dropped_old:
        st.info(f"Guardrail removed {dropped_old} old stories (older than 7 days).")

# --- Agent 2: template summary banao (LLM fail ho to yehi rahega) ---
picked["hinglish"] = picked.apply(lambda r: make_summary(r, language), axis=1)
picked["summary_source"] = "template"

# --- Agent 3: Trust Score lagao ---
scores = picked.apply(lambda r: trust_score(r, language), axis=1)
picked["trust"] = [s[0] for s in scores]
picked["trust_reasons"] = [s[1] for s in scores]

# --- Agent 4: rank karo — tere chune hue order me, phir sirf sabse important rakho ---
category_order = list(interests) + ([custom_topic] if custom_topic else [])
picked = rank_stories(picked, max_briefing, category_order)
picked = pick_important(picked, max_briefing)

# Links chhote karo — Google News ki link 500+ chars ki hoti hai
if not picked.empty and "link" in picked.columns:
    picked["link"] = picked["link"].apply(short_link)

# --- Phase 2: top stories pe Gemini LLM summary (sirf top N, token bachane ke liye) ---
llm_calls = 0
llm_failed = 0
total_in_tokens = 0
total_out_tokens = 0
llm_start = time.time()
if use_llm and gemini_key and not picked.empty:
    with st.spinner("Summarizer Agent is writing summaries with Gemini..."):
        for idx in picked.index:
            text, in_tok, out_tok = gemini_summarize(
                picked.at[idx, "title"], picked.at[idx, "summary_en"],
                picked.at[idx, "category"], gemini_key, language,
            )
            if text:
                picked.at[idx, "hinglish"] = text
                picked.at[idx, "summary_source"] = "gemini"
                llm_calls += 1
                total_in_tokens += in_tok
                total_out_tokens += out_tok
            else:
                llm_failed += 1
    if llm_calls:
        st.success(f"{llm_calls} summaries from Gemini — {total_in_tokens + total_out_tokens} tokens, est. ₹{estimate_cost_inr(total_in_tokens, total_out_tokens)} (₹0 on the free tier).")
    if llm_failed:
        st.info(f"LLM failed on {llm_failed} stories, template summaries used instead — the app kept running.")
llm_seconds = round(time.time() - llm_start, 1)

# --- LLMOps log: har briefing ka time / tokens / cost ---
log_briefing(len(picked), elapsed + llm_seconds, llm_calls, total_in_tokens, total_out_tokens)

# --- Human approval (HIL): tu approve kare, tabhi final ---
st.subheader(f"4 agents picked these {len(picked)} stories — approve them to make the briefing final")
approved_titles = []
approved_rows = []

for _, row in picked.iterrows():
    st.markdown(f"### {row['title']}")
    st.write(f"Category: {row['category']} | Summary: {row.get('summary_source', 'template')}")
    st.write(row["hinglish"])
    st.write(f"Source: {row['source']} | Date: {row['date'] or 'not given'} | Trust Score: {row['trust']}/100")
    st.write(f"Guardrail: {row['trust_reasons']}")
    if row.get("link"):
        st.link_button("Open original news", row["link"])
    if row["is_job"] == "Yes":
        st.warning("This is jobs-related NEWS, not a job opening — check the official site before applying.")
    if row["trust"] < 60:
        st.error("Low trust — please verify it yourself before approving.")
    ok = st.checkbox(f"Approve: {row['title']}", key=f"approve_{row['title']}")
    if ok:
        approved_titles.append(row["title"])
        approved_rows.append(row)
    st.divider()

if st.button("Build final briefing (approved stories only)"):
    if not approved_titles:
        st.warning("No stories approved yet — approve at least 1 first.")
    else:
        st.subheader("Your final briefing — Done for today")
        st.write(f"{len(approved_titles)} approved stories.")
        briefing_text = f"Morning Briefing — {len(approved_titles)} stories\n\n"
        for title in approved_titles:
            st.write("- " + title)
            briefing_text += f"- {title}\n"
        for row in approved_rows:
            if row.get("link"):
                briefing_text += f"  Link: {row['link']}\n"
        st.download_button(
            "Download briefing (.txt)", briefing_text, file_name="morning-briefing.txt"
        )
        st.success("That is Human-in-the-Loop — the agent suggested, you decided.")

# --- Phase 2: LLMOps Dashboard — har briefing ka time / tokens / cost ---
with st.expander("LLMOps Dashboard — time, tokens and cost"):
    if os.path.exists(LOG_FILE):
        try:
            log_df = pd.read_csv(LOG_FILE)
            st.write(f"Total briefings: {len(log_df)}")
            st.write(f"Total tokens: {int(log_df['input_tokens'].sum() + log_df['output_tokens'].sum())}")
            st.write(f"Total cost estimate: ₹{round(float(log_df['cost_inr_estimate'].sum()), 4)} (actual cost on the free tier: ₹0)")
            st.write(f"Average time per briefing: {round(float(log_df['seconds'].mean()), 1)}s")
            st.dataframe(log_df.tail(10), use_container_width=True)
        except Exception:
            st.write("Could not read the log — no briefing logged yet.")
    else:
        st.write("No logs yet — they will appear here after the first briefing.")
