# Phase 1 — Din 1: Research Agent (Easy Hinglish)

**Aaj ka goal:** Samajhna Research Agent kya karta hai, aur khud 1 RSS se 5 headlines nikalna.

## 1. Research Agent kya hai? (1 line me)

Research Agent ka kaam sirf ye hai: **tere interest ke hisab se aaj ki news dhoondh ke lana, aur duplicate + bina source wali news ko pehle hi hata dena.**

Ye Summarizer nahi hai, ye Guardrail nahi hai. Ye sirf dhoondhta hai.

## 2. RSS kya hai? (Simple)

Har news site apni headlines ka ek free feed deti hai, XML format me.
- Jaise newspaper ka front page, par computer padh sake aise format me.
- Google News RSS: `https://news.google.com/rss/search?q=artificial+intelligence&hl=en-IN&gl=IN&ceid=IN:en`
- Isme koi API key nahi chahiye, free hai, har roz nayi news aati hai.
- NewsAPI mat lena — paid $449/month hai, free wala 24 ghante purana deta hai.

## 3. Code me kya ho raha hai? (app.py, line by line, easy)

**Step A — Feed list banana:**
```python
RSS_FEEDS = {
    "AI News": ["https://news.google.com/rss/search?q=artificial+intelligence..."],
    "Jobs": ["https://news.google.com/rss/search?q=AI+Engineer+jobs+India..."],
}
```
Matlab: har interest ka apna RSS link hai.

**Step B — Feed padhna:**
```python
feed = feedparser.parse(feed_url)
```
`feedparser.parse` XML ko padh ke list bana deta hai: har item me title, link, published, summary, source hota hai.

Agar `feedparser` install nahi hai, to app Python ke built-in tools se padhta hai:
```python
# urllib + xml.etree — koi install nahi chahiye
req = urllib.request.Request(feed_url, headers={"User-Agent": "Mozilla/5.0"})
root = ET.fromstring(r.read())
```
Yehi fallback hai — isliye app rukta nahi.

**Step C — Duplicate hatana:**
```python
seen_titles = set()
if title in seen_titles:
    continue
seen_titles.add(title)
```
`set` matlab ek dabba jisme same cheez dobara nahi aati. Title pehle se hai to skip karo.

**Step D — Pandas filter:**
```python
df = pd.read_csv("data/sample_news.csv")
picked = df[df['category'] == 'AI News']
```
`df['category'] == 'AI News'` — har row ko check karo, sirf AI News wali rakho.
`df.apply(research_filter, axis=1)` — har row pe ek function chalao, True aaye to rakho, False aaye to hatao.

## 4. Caching kyun hai? (Production wali baat)

```python
@st.cache_data(ttl=1800)
def fetch_real_news_cached(...)
```
- `ttl=1800` matlab 30 minute tak dobara RSS hit nahi hoga.
- Har click pe news fetch karoge to slow hoga aur Google block kar dega.
- Production me caching zaroori hai.

## 5. Practice — Aaj ke 2 kaam (bhejna hai check ke liye)

**Practice 1 — 5 headlines nikalna (10 minute):**
Nayi file banao `day1_rss.py`, ye code likho aur chalao:
```python
import urllib.request, xml.etree.ElementTree as ET

url = "https://news.google.com/rss/search?q=artificial+intelligence&hl=en-IN&gl=IN&ceid=IN:en"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=15) as r:
    root = ET.fromstring(r.read())

for item in root.findall(".//item")[:5]:
    print("-", item.findtext("title"))
    print("  Source:", item.findtext("source"), "| Date:", item.findtext("pubDate"))
```
Output mujhe bhejo — 5 headlines aani chahiye.

**Practice 2 — App chalana (10 minute):**
```
pip install -r requirements.txt
streamlit run app.py
```
- Interest chuno: AI News, Cricket, aur custom me `UPSC` likho
- 2 stories approve karo, Final briefing banao, Download karo
- Screenshot bhejo

## 6. Mujhe tumse kya chahiye (sirf ye 3 cheezein)

1. Practice 1 ka output (5 headlines) — yahin chat me paste kar do
2. Practice 2 ka screenshot — app chala ke
3. GitHub repo banao: `morning-briefing-agent` — Public ya Private? Tu bata de, main batata hun kaise push karna hai

Gemini API key abhi nahi chahiye. Wo Din 8-9 me chahiye hogi, tab batata hun.

## 7. Kal kya hoga (Din 2 — Summarizer Agent)

Jab tu aaj ka practice bhej dega, tab Din 2 shuru karenge:
- 2-line Hinglish summary ka template kaise banta hai
- "Tere liye kyun" line kyun zaroori hai
- Ek story ka summary apne words me likhna

**Aaj ka rule:** Code copy-paste mat karna, samajh ke likhna. Agar koi line samajh na aaye, to us line ka number bhej, main wahi line samjha dunga.
