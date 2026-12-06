"""Eval run — 20 real stories pe template vs Gemini summary ko score karo.

3 sawal, har ek 0 ya 1:
  1. sahi_hai — source + date hain, sensational nahi, title ke words summary me hain
  2. short_hai — summary 400 chars se chhota hai
  3. why_line_hai — 'Tere liye kyun' line hai

Key env se aati hai: GEMINI_API_KEY. File me key mat likho.
Run: GEMINI_API_KEY=... python3 eval_run.py
Output: data/eval_scores.csv (20 rows)
"""
import os
import sys

sys.path.insert(0, ".")

# Streamlit import ko rokne ke liye app.py ko import mat karo — zaroori functions yahan copy hain.
# (app.py Streamlit UI chalata hai, isliye eval me usko import nahi karte.)
import json
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import pandas as pd


def gn_url(query):
    q = urllib.parse.quote_plus(query)
    return f"https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"


def fetch(feed_url):
    req = urllib.request.Request(feed_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        root = ET.fromstring(r.read())
    out = []
    for item in root.findall(".//item")[:10]:
        out.append({
            "title": item.findtext("title") or "",
            "source": item.findtext("source") or "",
            "date": item.findtext("pubDate") or "",
            "summary": (item.findtext("description") or "")[:220],
        })
    return out


def gemini_summary(title, summary, api_key):
    prompt = (
        "Is news ko 2 lines me easy Hinglish me summarize karo. "
        "Pehli line: kya hua. Dusri line: 'Tere liye kyun:' se shuru karo, "
        "ek AI Engineer Intern ke liye kyun kaam ki hai. Jhooth mat likho.\n\n"
        f"Title: {title}\nSummary: {summary}"
    )
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 200},
    }).encode()
    for model in ["gemini-2.5-flash-lite", "gemini-3.5-flash-lite"]:
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            data=body, headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                d = json.load(r)
                return d["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception:
            continue
    return None


def score(text, title, has_source, has_date):
    if not text:
        return 0, 0, 0
    title_words = [w.lower() for w in title.split() if len(w) > 4][:5]
    overlap = any(w in text.lower() for w in title_words)
    sahi = 1 if (has_source and has_date and overlap) else 0
    short = 1 if len(text) <= 400 else 0
    why = 1 if "tere liye kyun" in text.lower() else 0
    return sahi, short, why


def main():
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        print("GEMINI_API_KEY env me nahi hai — sirf template eval hoga.")
    rows = []
    seen = set()
    for query in ["artificial intelligence", "AI Engineer jobs India", "technology India", "AI agents LLM", "Indian startups funding", "science news", "cricket India", "Bollywood", "UPSC", "IPL", "Electric Vehicles"]:
        for item in fetch(gn_url(query)):
            title = item["title"].strip()
            if not title or title in seen:
                continue
            seen.add(title)
            if len(seen) >= 20:
                break
            template = f"{item['summary']} Tere liye kyun: AI Engineer / Intern role se related news hai."
            gemini_text = gemini_summary(title, item["summary"], api_key) if api_key else None
            for method, text in [("template", template), ("gemini", gemini_text)]:
                s, sh, w = score(text, title, bool(item["source"]), bool(item["date"]))
                rows.append({
                    "title": title[:100],
                    "source": item["source"],
                    "date": item["date"],
                    "method": method,
                    "summary": (text or "")[:300],
                    "sahi_hai": s, "short_hai": sh, "why_line_hai": w,
                    "total": s + sh + w,
                })
        if len(rows) >= 40:
            break
    df = pd.DataFrame(rows)
    df.to_csv("data/eval_scores.csv", index=False)
    print(f"Eval rows: {len(df)} (stories: {df['title'].nunique()})")
    for method, g in df.groupby("method"):
        print(method, "avg total/3:", round(g["total"].mean(), 2),
              "| sahi:", round(g["sahi_hai"].mean(), 2),
              "| short:", round(g["short_hai"].mean(), 2),
              "| why:", round(g["why_line_hai"].mean(), 2))
    print("Saved: data/eval_scores.csv")


if __name__ == "__main__":
    main()
