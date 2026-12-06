# Morning Briefing Agent

Subah 7 baje ki Hinglish briefing — AI news + Jobs + tere interests, sirf 5 stories. 4 agents + Human approval.

## Kyun alag hai?
- **Hinglish briefing** — TLDR, Rundown, Brief.news, Particle, Briefly me kisi me nahi
- **India jobs track** — jobs se related news, opening ho to official site check karke apply karo
- **News + Tasks** — briefing me aaj ke 3 tasks bhi
- **Human-in-the-Loop** — agent suggest karta hai, final tu approve karta hai
- **Guardrail + Trust Score** — source, date, link, sensational claim aur purani news check

## Agents
1. **Research Agent** — Google News RSS (free, no API key), duplicate hatata hai, 30 min caching
2. **Summarizer Agent** — 2-line Hinglish summary (abhi template, aage Gemini LLM)
3. **Guardrail Agent** — Trust Score 0-100, sirf last 7 din ki news
4. **Personalizer Agent** — Jobs ko +10 boost, Trust se rank, top 5

## Chalao (local)
```bash
pip install -r requirements.txt
streamlit run app.py
```
Phir kholo: http://localhost:8501

## Deploy (free)
Streamlit Cloud — share.streamlit.io se GitHub repo connect karo, main file `app.py`.
Vercel pe Streamlit nahi chalega. Streamlit Cloud free wala 12 ghante bina traffic ke so jata hai, visitor wake button se jaga sakta hai.

7 baje auto briefing ke liye Streamlit ko jagane pe depend mat karo — Phase 3 me alag scheduler (GitHub Actions) Telegram/Email pe bhejega.

## Cost — ₹0 start
- RSS free, Gemini free tier, Streamlit Cloud free
- GPT-4o-mini se 1 user ka ~₹15/month (aage, jab LLM jode)

## Files
- `app.py` — poora app, clean code, har function pe comment
- `data/sample_news.csv` — seekhne ke liye sample data
- `requirements.txt` — pandas, streamlit, feedparser
- `PLAN.md`, `ROADMAP.md` — plan aur 35-din roadmap
- `DAY1-Research-Agent.md`, `DAY2-Summarizer-Agent.md`, `DAY3-Guardrail-Agent.md` — din-wise seekhne wale notes

## Aage (roadmap)
- Phase 2: Gemini LLM summary, Eval (20 stories), LLMOps dashboard
- Phase 3: Email/Telegram 7am auto, WhatsApp ready-text
- Phase 4: Testing, logging, config, security
- Phase 5: Demo video, portfolio, LinkedIn

Built by Ishwar Soni — B.Tech CSE student, AI Engineer Intern.
