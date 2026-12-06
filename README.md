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

## Phase 4 — Hardening (complete, 6 Dec 2026)
- **Config:** `config/interests.yaml` — 13 interests, RSS queries aur "Tere liye kyun" lines ab code se bahar. Naya interest add karna ho to yaml me ek block daal do. Keys kabhi yaml me nahi.
- **Tests:** `tests/test_briefing.py` — 18 unit tests, har agent ke alag (Research mock, Guardrail, Summarizer, Config, Delivery). Run: `python3 -m pytest tests/ -q` → 18 passed. GitHub Actions me bhi har run se pehle tests chalte hain.
- **Performance:** Parallel fetch — 13 interests, 15 feeds, 89 stories, **3.2s** (target ≤10s).
- **Logging:** Har run `logs/daily_briefing.log` me (fetch counts, guardrail, Telegram parts, time) + `logs/briefing_log.csv` me cost log.
- **Security check:** `.env` git-ignored aur untracked hai, sirf `.env.example` tracked hai. Git history me Gemini key / Telegram token / bot ID ka koi trace nahi (git log -S scan, 0 matches).

## Phase 3 — Delivery + Scheduling (complete code, 6 Dec 2026; Telegram token baaki)
- **Daily sender:** `daily_briefing.py` — RSS + Gemini + Guardrail + top 5, Telegram pe bhejta hai, Email format txt + WhatsApp-ready chunks (1000-char parts) file me save karta hai. Dry-run test pass: 30 stories, 5/5 feeds, 13 purani hati, Gemini 5/5, 14.2s.
- **Auto subah 7 baje:** `.github/workflows/daily-briefing.yml` — roz 01:30 UTC = 07:00 IST, GitHub Actions se chalta hai. Manual run bhi kar sakte ho.
- **Secrets (GitHub repo Settings > Secrets):** `GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` — kabhi code me nahi.
- **Telegram bot banane ke steps:** Telegram me @BotFather ko `/newbot` bhejo, naam do, token milega. Phir apne bot ko koi message bhejo, phir `https://api.telegram.org/bot<TOKEN>/getUpdates` kholo — `chat.id` milega. Dono ko GitHub Secrets me daalo.
- **WhatsApp:** Full Cloud API nahi — pehle Telegram/Email. WhatsApp-ready text `morning-briefing-whatsapp.txt` me banta hai, copy-paste karke bhej sakte ho.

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
