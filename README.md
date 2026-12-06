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
2. **Summarizer Agent** — 2-line Hinglish summary, Gemini LLM se (key ho to), nahi to template fallback
3. **Guardrail Agent** — Trust Score 0-100, sirf last 7 din ki news
4. **Personalizer Agent** — Jobs ko +10 boost, Trust se rank, top 5

## Phase 2 — LLM + Eval + LLMOps (complete, 6 Dec 2026)
- **LLM:** Gemini `gemini-2.5-flash-lite` (fallback `gemini-3.5-flash-lite`). Note: `gemini-2.5-flash` naye users ko nahi mil raha, isliye lite use kar rahe hain. Key `.env` ya Streamlit secrets se aati hai, kabhi code/GitHub me nahi.
- **Eval (19 stories, `data/eval_scores.csv`):** 3 sawal — sahi hai? short hai? "Tere liye kyun" line hai? Gemini avg **2.63/3**, template avg **2.16/3**. (Target 20 stories tha, RSS duplicates ki wajah se 19 unique mile — imaandaari se 19 likha hai.)
- **LLMOps Dashboard:** App me expander — har briefing ka time, tokens, cost estimate (free tier me ₹0). Log: `logs/briefing_log.csv`.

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
