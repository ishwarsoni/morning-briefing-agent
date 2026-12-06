# Morning Briefing Agent

Subah 7 baje ki briefing — AI news + Jobs + tere interests, sirf sabse important stories (3-10, Trust ke hisaab se). Language: Hinglish ya English (default English). 4 agents + Human approval.

**Live:** [Streamlit App](https://morning-briefing-agent.streamlit.app/) · **Telegram bot:** [@morning_briefing_news_agent_bot](https://t.me/morning_briefing_news_agent_bot) · **Repo:** [github.com/ishwarsoni/morning-briefing-agent](https://github.com/ishwarsoni/morning-briefing-agent)

## Kyun alag hai?
- **Hinglish briefing** — TLDR, Rundown, Brief.news, Particle, Briefly me kisi me nahi
- **India jobs track** — jobs se related news, opening ho to official site check karke apply karo
- **News + Tasks** — briefing me aaj ke 3 tasks bhi
- **Human-in-the-Loop** — agent suggest karta hai, final tu approve karta hai
- **Guardrail + Trust Score** — source, date, link, sensational claim aur purani news check

## Architecture

```
Google News RSS (free) ──> Research Agent ──> Guardrail Agent ──> Personalizer ──> Summarizer ──> Delivery
                              (fetch + dedup)    (Trust 0-100,         (Jobs +10,        (Gemini LLM,
                                                 sirf 7 din)           Trust rank)        template fallback)
                                                                                                │
                                                              ┌─────────────────────────────────┘
                                                              ▼
                                              Telegram (7am auto) · Email txt · WhatsApp chunks
```

| Agent | Kaam | Tech |
|---|---|---|
| Research | 13 interests, 15 RSS feeds, parallel fetch, dedup | Google News RSS, ThreadPool |
| Guardrail | Trust Score 0-100, sirf last 7 din, sensational check | Rule-based, test-covered |
| Personalizer | Jobs ko +10 boost, Trust se rank, top 5 | Ranking |
| Summarizer | 2-line Hinglish summary, "Tere liye kyun" line | Gemini 2.5-flash-lite, template fallback |
| Scheduler | Roz subah 7 baje IST, retry 2×, tests pehle | GitHub Actions (cron 01:30 UTC) |

## Live results (verified 6 Dec 2026)
- **Streamlit app:** 30 real stories, 26 sources, ~3s, 5/5 feeds
- **Eval (19 stories):** Gemini avg **2.63/3**, template avg **2.16/3** (`data/eval_scores.csv`)
- **Telegram delivery:** briefing 2 parts me aati hai (Telegram 4096-char limit)
- **GitHub Actions:** manual run pass, 32s, tests + briefing dono chale
- **Performance:** 13 interests, 89 stories, **3.2s** (target ≤10s)
- **Tests:** 18 unit tests, **18/18 pass** (`python3 -m pytest tests/ -q`)

## Cost — ₹0 start

| Cheez | 1 user | 100 users | 1000 users |
|---|---|---|---|
| RSS (Google News) | ₹0 | ₹0 | ₹0 |
| Gemini 2.5-flash-lite (free tier) | ₹0 | ₹0 | ~₹1,500/mo |
| Streamlit Cloud (free) | ₹0 | ₹0 | — |
| GitHub Actions (free tier) | ₹0 | ₹0 | ₹0 |
| Telegram delivery | ₹0 | ₹0 | ₹0 |
| **Total** | **₹0** | **₹0** | **~₹1,500/mo** |

GPT-4o-mini se 1 user ka ~₹15/month hota — isliye Gemini free tier use kar rahe hain. WhatsApp Cloud API (baad me, v3): Marketing ₹0.86/msg, Utility ₹0.115/msg.

## Limits (imaandaari se)
- Streamlit Cloud free app 12 ghante bina traffic ke so jata hai — 7am briefing isliye GitHub Actions se chalti hai, Streamlit se nahi
- Eval 19 stories ka hai (target 20 tha, RSS duplicates ki wajah se 19 unique mile)
- Gemini kabhi kabhi fail hota hai (live run me 3/5 stories pe chala) — tab template summary use hota hai, app kabhi crash nahi karta
- Jobs = jobs-related NEWS, job openings nahi — apply se pehle official site check karo
- Google News RSS links lambe hote hain, isliye WhatsApp/Telegram me briefing 2-5 parts me aati hai

## Chalao (local)
```bash
pip install -r requirements.txt
streamlit run app.py          # dashboard: http://localhost:8501
python3 daily_briefing.py --dry-run        # bina bheje test
python3 daily_briefing.py --send-telegram  # Telegram pe bhejo
```

## Setup (Telegram + 7am auto)
1. `.env` banao (`.env.example` dekho): `GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
2. Telegram bot: @BotFather → `/newbot` → token `.env` me
3. Chat ID: @userinfobot ko Start karo → ID milega
4. GitHub repo Settings → Secrets → teeno secrets daalo
5. `.github/workflows/daily-briefing.yml` roz 01:30 UTC = 07:00 IST chalega. Manual run: Actions tab → Run workflow

## Files
- `app.py` — Streamlit dashboard (Research + Summarizer + Guardrail + Personalizer + HIL + LLMOps)
- `daily_briefing.py` — 7am sender (RSS + Gemini + Guardrail + Telegram/Email/WhatsApp)
- `config/interests.yaml` — 13 interests, RSS queries, "Tere liye kyun" lines (code se bahar)
- `tests/test_briefing.py` — 18 unit tests
- `eval_run.py`, `data/eval_scores.csv` — Eval (Gemini 2.63/3 vs template 2.16/3)
- `data/sample_news.csv` — seekhne ke liye sample data
- `.github/workflows/daily-briefing.yml` — 7am auto scheduler
- `PLAN.md`, `ROADMAP.md` — plan aur 35-din roadmap
- `DAY1-Research-Agent.md`, `DAY2-Summarizer-Agent.md`, `DAY3-Guardrail-Agent.md` — din-wise seekhne wale notes
- `DEMO_SCRIPT.md` — 2-minute demo video ka script

## Phases (sab complete, 6 Dec 2026)
- **Phase 0-1:** MVP — Research, Summarizer, Guardrail, Personalizer, HIL
- **Phase 2:** Gemini LLM summary, Eval 19 stories, LLMOps dashboard
- **Phase 3:** Telegram delivery, 7am GitHub Actions auto, WhatsApp-ready chunks
- **Phase 4:** Config yaml, parallel fetch, 18 tests, logging, security check (clean)
- **Phase 5:** Final README, demo video script, portfolio, LinkedIn

Built by Ishwar Soni — B.Tech CSE student, AI Engineer Intern.
