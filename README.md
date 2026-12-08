# Morning Briefing Agent

A 7am briefing — AI news + Jobs + your interests, only the most important stories (3-10, picked by Trust Score). Language: Hinglish or English (default English). 4 agents, fully automated.

**Live:** [Streamlit App](https://morning-briefing-agent.streamlit.app/) · **Telegram bot:** [@morning_briefing_news_agent_bot](https://t.me/morning_briefing_news_agent_bot) · **Repo:** [github.com/ishwarsoni/morning-briefing-agent](https://github.com/ishwarsoni/morning-briefing-agent)

## What makes it different?
- **Hinglish briefing** — none of TLDR, Rundown, Brief.news, Particle, Briefly offer it
- **India jobs track** — jobs-related news; if it is an opening, check the official site before applying
- **Fully automated** — the agents fetch, summarize, check and rank; guardrails decide what passes
- **Guardrail + Trust Score** — checks source, date, link, sensational claims and old news

## Architecture

```
Google News RSS (free) ──> Research Agent ──> Guardrail Agent ──> Personalizer ──> Summarizer ──> Delivery
                              (fetch + dedup)    (Trust 0-100,         (Jobs +10,        (Gemini LLM,
                                                 last 7 days only)     Trust rank)        template fallback)
                                                                                                │
                                                              ┌─────────────────────────────────┘
                                                              ▼
                                              Telegram (7am auto) · Email txt · WhatsApp chunks
```

| Agent | What it does | Tech |
|---|---|---|
| Research | 13 interests, 15 RSS feeds, parallel fetch, dedup | Google News RSS, ThreadPool |
| Guardrail | Trust Score 0-100, last 7 days only, sensational-claim check | Rule-based, test-covered |
| Personalizer | +10 boost for Jobs, rank by Trust, top 5 | Ranking |
| Summarizer | 3-4 line summary, "Why it matters for you" line | Gemini 2.5-flash-lite, template fallback |
| Scheduler | Every morning 7am IST, 2 retries, tests first | GitHub Actions (cron 01:30 UTC) |

## Live results (verified 7 Dec 2026)
- **Streamlit app:** 30 real stories, 26 sources, ~3s, 5/5 feeds
- **Eval (19 stories):** Gemini avg **2.63/3**, template avg **2.16/3** (`data/eval_scores.csv`)
- **Telegram delivery:** briefing arrives in 2 parts (Telegram 4096-char limit)
- **GitHub Actions:** manual runs pass, tests and briefing both run (latest run #7, 36s)
- **Performance:** 13 interests, 89 stories, **3.2s** (target ≤10s)
- **Tests:** 38 unit tests, **38/38 pass** (`python3 -m pytest tests/ -q`)

## Cost — ₹0 to start

| Item | 1 user | 100 users | 1000 users |
|---|---|---|---|
| RSS (Google News) | ₹0 | ₹0 | ₹0 |
| Gemini 2.5-flash-lite (free tier) | ₹0 | ₹0 | ~₹1,500/mo |
| Streamlit Cloud (free) | ₹0 | ₹0 | — |
| GitHub Actions (free tier) | ₹0 | ₹0 | ₹0 |
| Telegram delivery | ₹0 | ₹0 | ₹0 |
| **Total** | **₹0** | **₹0** | **~₹1,500/mo** |

With GPT-4o-mini, 1 user costs ~₹15/month — that is why we use the Gemini free tier. WhatsApp Cloud API (later, v3): Marketing ₹0.86/msg, Utility ₹0.115/msg.

## Limits (stated honestly)
- Streamlit Cloud free apps sleep after 12 hours without traffic — that is why the 7am briefing runs on GitHub Actions, not Streamlit
- Eval covers 19 stories (target was 20; only 19 unique stories were found because of RSS duplicates)
- Gemini sometimes fails (3 out of 5 stories in a live run) — then the template summary is used, and the app never crashes
- Jobs means jobs-related NEWS, not job openings — check the official site before applying
- Google News RSS links are long, so the briefing arrives in 2-5 parts on WhatsApp/Telegram

## Run it (local)
```bash
pip install -r requirements.txt
streamlit run app.py          # dashboard: http://localhost:8501
python3 daily_briefing.py --dry-run        # test without sending
python3 daily_briefing.py --send-telegram  # send on Telegram
```

## Setup (Telegram + 7am auto)
1. Create `.env` (see `.env.example`): `GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
2. Telegram bot: @BotFather → `/newbot` → put the token in `.env`
3. Chat ID: start @userinfobot → you get the ID
4. GitHub repo Settings → Secrets → add all three secrets
5. `.github/workflows/daily-briefing.yml` runs daily at 01:30 UTC = 07:00 IST. Manual run: Actions tab → Run workflow

## Files
- `app.py` — Streamlit dashboard (Research + Summarizer + Guardrail + Personalizer + LLMOps)
- `daily_briefing.py` — 7am sender (RSS + Gemini + Guardrail + Telegram/Email/WhatsApp)
- `config/interests.yaml` — 13 interests, RSS queries, "Why it matters for you" lines (outside the code)
- `tests/test_briefing.py` — 38 unit tests
- `eval_run.py`, `data/eval_scores.csv` — Eval (Gemini 2.63/3 vs template 2.16/3)
- `data/sample_news.csv` — sample data for learning
- `.github/workflows/daily-briefing.yml` — 7am auto scheduler
- `PLAN.md`, `ROADMAP.md` — plan and 35-day roadmap
- `DAY1-Research-Agent.md`, `DAY2-Summarizer-Agent.md`, `DAY3-Guardrail-Agent.md` — day-wise learning notes
- `DEMO_SCRIPT.md` — script for the 2-minute demo video
- `morning-briefing-agent-demo-v4.mp4` — final demo video (real screen recording)

## Phases (all complete, 6 Dec 2026)
- **Phase 0-1:** MVP — Research, Summarizer, Guardrail, Personalizer, HIL
- **Phase 2:** Gemini LLM summaries, Eval on 19 stories, LLMOps dashboard
- **Phase 3:** Telegram delivery, 7am GitHub Actions automation, WhatsApp-ready chunks
- **Phase 4:** Config YAML, parallel fetch, 38 tests, logging, security check (clean)
- **Phase 5:** Final README, demo video script, portfolio, LinkedIn

Built by Ishwar Soni — B.Tech CSE student, AI Engineer Intern.
