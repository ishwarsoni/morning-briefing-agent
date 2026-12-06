# Morning Briefing Agent — PROPER ROADMAP (Production Level)

**Project:** Morning Briefing Agent
**Version:** v3 Production — har interest par news, real RSS daily
**Date:** 6 Dec 2026
**Type:** Multi-Agent / Human-in-the-Loop + Guardrails / Eval + LLMOps
**Rating:** 8/10 abhi, 9.5/10 jab production complete hoga
**Time:** 4-6 hafte, roz 2 ghante (total 50-60 ghante)
**Kharcha start me:** ₹0 — RSS free + Gemini free tier + Streamlit free
**Skills (sirf mentioned wale):** Python, Pandas, RAG / LLM apps, Scikit-learn, Streamlit, Computer Vision nahi chahiye isme

---

## 1. Goal — Production ka matlab kya hai?

Production matlab sirf demo chal jana nahi hai. Production matlab ye 6 cheezein:

1. **Har roz chalega** — subah 7 baje bina tu bole briefing ready ho
2. **Har interest par chalega** — AI, Jobs, Tech ke alawa Cricket, Bollywood, Finance, UPSC, Crypto, IPL, jo bhi tu likhe
3. **Galat news pe rukega** — source/date/link na ho to Trust Score kam hoga, aur tu approve nahi karega to final me nahi aayega
4. **Ek feed fail ho to app nahi rukega** — baki feeds se news aayegi
5. **Kharcha pata hoga** — har briefing me kitna time aur kitna paisa laga, dashboard me dikhega
6. **Koi bhi chala sake** — README padh ke, 2 minute me app chala sake, GitHub pe code saaf ho

**Success criteria (production complete kab manenge):**
- 7 din lagatar, bina error ke, subah real news se briefing bani
- 13 interests + 3 custom topics (UPSC, Crypto, IPL) pe test pass
- 20 stories ka Eval score likha hua hai
- GitHub repo public, README + demo video + cost table hai
- Interview ke 15 sawal ke jawab tu apne words me de sakta hai

---

## 2. Problem aur Solution — 1 line me

**Problem:** Subah har koi AI news, jobs aur apne din ka plan alag-alag apps me dhoondhta hai — 15 minute sirf apps kholne me nikal jate hain, aur phir bhi kaam ki cheez miss ho jati hai.

**Research se kya mila (6 Dec 2026, 6 apps check kiye):**
TLDR AI, The Rundown AI, Brief.news, Particle, Briefly, Gemini Daily Brief — inme se koi bhi ye 4 cheezein ek saath nahi karta:
1. Hinglish briefing — sab English only hain
2. India jobs / internships track — koi nahi karta
3. News + calendar / tasks combine — Gemini karta hai par news nahi deta, aur wo US-only hai
4. Sach me personalised + finishable briefing — TLDR/Rundown/Briefly sabko same issue bhejte hain

**Solution:** 4 agents mil ke kaam karte hain, tu approve karta hai.
1. **Research Agent** — interest ke hisab se real RSS se news lata hai
2. **Summarizer Agent** — 2-line Hinglish summary + "Tere liye kyun" line
3. **Guardrail Agent** — Trust Score 0-100, source/date/link/sensational check
4. **Personalizer Agent** — Jobs ko upar, Trust Score se sort, sirf 5-10 stories rakhta hai
**Human-in-the-Loop:** Sirf approved stories final briefing me aati hain.

---

## 3. Har Interest — Poori List

**Fixed 13 interests (app me pehle se hain):**
AI News, Jobs, Tech, Startups, Finance, Cricket, Sports, Bollywood, Politics, World, Science, Health, Education

**Custom topic (koi bhi likh sakte ho):**
UPSC, Crypto, IPL, Electric Vehicles, Space, Gaming, etc. — text box me likho, uski bhi RSS news aayegi.
Test kiya hua hai: Cricket 100 items, Bollywood 104, UPSC 100, Crypto 101, IPL 108 — sab aaj ki news thi.

**Jobs par saaf baat:**
Jobs category me **jobs se related NEWS** aayegi, real job opening list nahi aayegi. Real openings ke liye alag source chahiye, wo Phase 3 me hai. Koi bhi job row ko real opening samajh ke apply mat karna, official site check karna.

---

## 4. Tech Stack — Production

| Kaam | Tool | Kyun yehi? | Kharcha |
|---|---|---|---|
| Language | Python 3.12 | Tera mentioned skill hai | ₹0 |
| UI | Streamlit | Fast demo, free hosting | ₹0 |
| Data | Pandas | CSV / DataFrame, tera skill hai | ₹0 |
| News source | Google News RSS + feedparser / stdlib fallback | Free, no API key, daily fresh. NewsAPI mat lena — paid $449/month hai, free wala 24 ghante purana deta hai | ₹0 |
| LLM summary | Gemini 2.5 Flash (free tier) | Paid rate $0.30 input / $2.50 output per 1M tokens, par free tier me 1 user ke liye kaafi hai. Backup: GPT-4o-mini $0.15 / $0.60 per 1M tokens — 1 user ka ~₹15/month | ₹0 start |
| Secrets | `.env` file + `.gitignore` | API key kabhi code me mat likhna, kabhi GitHub pe mat dalna | ₹0 |
| Hosting v1 | Streamlit Cloud | Free | ₹0 |
| Scheduling | Cron / GitHub Actions (Phase 3) | Subah 7 baje auto run | ₹0 |
| Delivery | Email / Telegram Bot (free), WhatsApp Cloud API (paid, baad me) | Telegram free hai, WhatsApp Marketing ₹0.86/message hai, isliye pehle Telegram | ₹0 demo |

**File structure (production):**
```
morning-briefing-agent/
  app.py                  # Streamlit app — 4 agents + HIL
  requirements.txt        # pandas, streamlit, feedparser
  README.md               # Problem, architecture, kaise chalaye, cost, limits
  ROADMAP.md              # Ye file — pura roadmap
  PLAN.md                 # Short plan
  config/
    interests.yaml        # 13 interests + RSS URLs (Phase 2 me)
  data/
    sample_news.csv       # Sirf seekhne ke liye, real news nahi
    eval_scores.csv       # Eval ke scores (Phase 2 me)
  logs/
    briefing_log.csv      # Har briefing ka time/cost (LLMOps, Phase 2 me)
  .env.example            # GEMINI_API_KEY= yahan likho — asli key mat dalna
  .gitignore              # .env ko GitHub se bahar rakhega
```

---

## 5. Architecture — Simple Words Me

```
Subah 7 baje
   |
   v
[Research Agent] -- RSS se news lao (13 interests + custom)
   |  - duplicate hatao
   |  - source/date/link check karo
   v
[Summarizer Agent] -- 2-line Hinglish summary + "Tere liye kyun"
   |  - v1: template, v2: Gemini LLM
   v
[Guardrail Agent] -- Trust Score 0-100
   |  - source nahi: -30, date nahi: -20, link nahi: -10, sensational: -30
   |  - score < 60 ho to red warning
   v
[Personalizer Agent] -- Jobs upar, Trust se sort, sirf 5-10 rakho
   |
   v
[Human Approval — TU] -- checkbox se approve karo
   |  - bina approve ke kuch final nahi
   v
[Final Briefing] -- Download .txt / Email / Telegram
   |
   v
[LLMOps Dashboard] -- har briefing ka time + tokens + cost log karo
```

**Interview me yehi diagram samjhana hai.** Single agent se kaam kyun nahi chalega? Kyunki ek agent news bhi laye, summary bhi kare, fact-check bhi kare — to galti pakadni mushkil hoti hai. 4 agents me har ek ka kaam alag hai, aur beech me human hai.

---

## 6. Phases — Proper Timeline

### Phase 0 — Setup (Day 0, 1 ghanta)
**Deliverable:** App laptop pe chal raha hai, GitHub repo bana hua hai.
1. Python 3.12 check — `python --version`
2. VS Code + Python extension
3. GitHub repo: `morning-briefing-agent`
4. Files copy karo: `app.py`, `PLAN.md`, `ROADMAP.md`, `data/sample_news.csv`, `requirements.txt`
5. Chalao:
```
pip install -r requirements.txt
streamlit run app.py
```
6. Screenshot lo — pehla proof.
**Seekhne ko:** Streamlit basics — `st.title`, `st.multiselect`, `st.checkbox`, `st.button`
**Done kab:** Bina error ke app khulta hai, 2 stories approve karke final briefing banti hai.

### Phase 1 — MVP v1 Demo (Din 1-5, roz 2 ghante) — HO GAYA, app.py v3 me hai
**Deliverable:** 4 agents template se, HIL approval, Trust Score.
- **Din 1 — Research Agent:** Interest filter + source/date check. Pandas — `pd.read_csv`, `df[df['category'] == 'AI News']`, `apply` kya karta hai. Practice: CSV me 2 nayi sample stories add karo.
- **Din 2 — Summarizer Agent:** 2-line Hinglish summary template se. Function banana — `def hinglish_summary(row):`. Practice: Ek story ka summary apne words me likho.
- **Din 3 — Guardrail Agent:** Trust Score rules samajhna. If-else, list check. Practice: Sensational wali story ka score haath se nikalo, app se milao.
- **Din 4 — Personalizer + HIL:** Sorting — `sort_values`, `head(5)`, checkbox/button. Practice: Apne 3 tasks likho, 2 stories approve karo, screenshot bhejo.
- **Din 5 — Polish + GitHub:** README likho, honest limits likho: "v1 me summary template-based hai, real LLM nahi hai. Job rows SAMPLE hain." Push karo.
**Done kab:** Koi bhi README padh ke 2 minute me app chala sake.

### Phase 2 — Real + LLM + Eval + LLMOps (Din 6-14, roz 2 ghante) — ABHI YAHAN HAI
**Deliverable:** Real RSS daily, Gemini summary, Eval scores, cost/time dashboard.

**Din 6-7 — Real RSS, har interest:**
- Google News RSS se 13 interests + custom topic. `feedparser` aur stdlib fallback dono hain — ek fail ho to dusra chalega.
- Caching 30 minute — `st.cache_data(ttl=1800)` — har click pe RSS hit nahi hoga.
- Ek feed fail ho to baki chalenge, failed count dikhega.
- **Practice:** Cricket, Bollywood, UPSC — teeno pe news lao, pehli headline likho.
- **Done kab:** 13 interests + 1 custom topic pe news aati hai, duplicate nahi hai, har story pe original link hai.

**Din 8-9 — LLM Summary (Gemini Free):**
- `.env` me `GEMINI_API_KEY` rakho, code me kabhi mat likhna. `.gitignore` me `.env` add karo.
- Prompt: "Is news ko 2 lines me Hinglish me summarize karo, aur ek line me batao mere liye kyun kaam ki hai. Interest: AI Jobs."
- Agar key nahi hai ya API fail ho, to template summary pe wapas aa jao — crash nahi hona chahiye. Yehi production fallback hai.
- **Practice:** Ek hi news ko template se aur Gemini se summarize karo, farak likho.
- **Done kab:** 5 stories pe LLM summary banta hai, aur key fail hone pe bhi app chalta hai.

**Din 10-11 — Eval Set (Guardrails / Eval):**
- 20 stories pe summary ko 3 sawal pe score karo: (1) Sahi hai? (2) Short hai? (3) "Tere liye kyun" line hai?
- Scores `data/eval_scores.csv` me likho.
- Agar LLM summary galat ho, to Guardrail low Trust Score de.
- **Practice:** 5 stories ko khud score karo, ek galti pakdo.
- **Done kab:** Eval file me 20 rows hain, aur tu bata sakta hai summary kitna sahi hai.

**Din 12-14 — LLMOps Dashboard:**
- Har briefing ka log rakho: date, stories kitni, time kitna laga, tokens kitne, cost kitna.
- Streamlit me dashboard: Aaj kitni briefing bani, average time, average cost.
- Cost formula: input tokens x rate + output tokens x rate. Gemini free me ₹0, GPT-4o-mini se ~₹0.50 per briefing.
- **Practice:** Ek briefing ka cost haath se nikalo.
- **Done kab:** Dashboard me 3 din ka cost/time dikhta hai.

### Phase 3 — Delivery + Scheduling (Din 15-20, roz 2 ghante)
**Deliverable:** Subah 7 baje auto briefing, Email/Telegram pe mile.

**Din 15-16 — Email + Telegram (Free):**
- Final approved briefing ko .txt download + Email format me dikhao.
- Telegram Bot: BotFather se bot banao, token `.env` me rakho. Bot API free hai.
- **Done kab:** Telegram pe subah ki briefing aati hai.

**Din 17-18 — Scheduling (Subah 7 baje auto):**
- Cron / GitHub Actions se roz subah 7 baje app ka fetch part chalao.
- Agar RSS down ho to retry 2 baar, phir bhi na aaye to Sample mode mat dikhao — user ko "aaj news nahi mili, dobara try karo" dikhao. Galat news dikhane se behtar hai kuch na dikhana.
- **Done kab:** 3 din lagatar subah 7 baje briefing ready hoti hai, bina tu bole.

**Din 19-20 — WhatsApp (Plan + Demo, Full Product Nahi):**
- WhatsApp Cloud API official tarika hai, par Marketing message ₹0.86/message padega, briefing 2-3 tukdo me jayegi.
- Isliye v3 me sirf WhatsApp-ready text banao — 1000 characters ke tukde, copy-paste karke bhej sake.
- Full Cloud API tabhi lagana jab 100+ users ho. Pehle Telegram/email se kaam chalao.
- **Seekhne ko:** Email vs WhatsApp vs Telegram me delivery cost ka farak.

### Phase 4 — Production Hardening (Din 21-28, roz 2 ghante)
**Deliverable:** App tutega nahi, test pass honge, code saaf hoga.
1. **Testing:** Har agent ka alag test — Research Agent: 5 feeds me se 1 fail ho to bhi 4 se news aaye. Guardrail: sensational story ka score < 60 aaye. Personalizer: Jobs hamesha upar aaye.
2. **Logging:** Har error ko `logs/` me likho, user ko simple message dikhao, technical error mat dikhao.
3. **Config file:** `config/interests.yaml` me interests aur RSS URLs rakho, code me hardcode mat karo. Naya interest add karna ho to sirf yaml badlo.
4. **Security:** API key, Telegram token — sab `.env` me. GitHub pe kabhi mat dalna. `git log` me bhi key nahi honi chahiye.
5. **Performance:** 13 interests pe fetch 10 second se zyada na lage. Caching se dobara fetch na ho.
**Done kab:** 7 din lagatar bina error ke chala, aur 3 alag interests pe test pass.

### Phase 5 — Portfolio + Interview Ready (Din 29-35, roz 1-2 ghante)
**Deliverable:** GitHub public, demo video, portfolio, LinkedIn post.
1. **Demo video (2 minute):** Interest chuno, 5 stories aayi, 1 low-trust wali ko reject karo, 3 approve karo, final briefing banao, dashboard dikhao.
2. **README final:** Architecture diagram, 4 agents ka flow, HIL kahan hai, Guardrail kahan hai, cost kitna hai, limits kya hain.
3. **GitHub:** Repo public karo, README me demo video link, honest limits likho.
4. **Portfolio:** ishwarsoni.me pe second project ke roop me add karo — OncoLink ke baad ye dusra.
5. **LinkedIn:** Ek post — problem, 4 agents, kya seekha, GitHub link. College ka naam mat likhna.
**Done kab:** Koi recruiter repo khole to 2 minute me samajh jaye tu ne kya banaya, aur kyun banaya.

---

## 7. Total Time + Cost — Production

| Phase | Din | Kaam | Kharcha |
|---|---|---|---|
| Phase 0 Setup | Day 0 | Python, GitHub, app chalao | ₹0 |
| Phase 1 MVP v1 | Din 1-5 | 4 agents template se, HIL | ₹0 |
| Phase 2 Real + LLM + Eval + LLMOps | Din 6-14 | RSS har interest + Gemini + Eval + dashboard | ₹0 (Gemini free) |
| Phase 3 Delivery + Scheduling | Din 15-20 | Email/Telegram, subah 7 baje auto | ₹0 |
| Phase 4 Hardening | Din 21-28 | Testing, logging, config, security | ₹0 |
| Phase 5 Portfolio | Din 29-35 | Video, README, GitHub, LinkedIn | ₹0 |
| **Total** | **~35 din, roz 2 ghante** | **Demo se production tak** | **₹0 start** |

**Scale pe kharcha (GPT-4o-mini se, Gemini free na ho to):**
- 1 user: ~₹15/month
- 100 users: ~₹1,500/month + WhatsApp Utility ₹345/month ya Marketing ₹2,600/month
- 1000 users: ~₹15,000/month + WhatsApp accordingly
- **Isliye start Gemini Free + RSS + Telegram se karo. WhatsApp tabhi jab users badhen.**

---

## 8. Interview Prep — 15 Sawal, Jawab Taiyar Rakhna

1. RAG se ye alag kaise hai?
2. Single agent se kaam kyun nahi chalega, Multi-Agent kyun chahiye?
3. Human approval kyun zaroori hai? Bina iske kya risk hai?
4. Guardrail me Trust Score kaise nikala?
5. Summary galat ho to kya hoga? Eval kaise kiya?
6. Per briefing cost kitna hai? Gemini free vs GPT-4o-mini me kya farak hai?
7. NewsAPI kyun nahi liya? RSS kyun liya?
8. WhatsApp pe kyun nahi bheja pehle din se?
9. 1000 users aaye to cost aur system kya hoga?
10. Ek feed fail ho to kya hoga? Caching kyun lagayi?
11. Duplicate news kaise hatayi?
12. Custom topic kaise kaam karta hai? Koi bhi topic likhne pe news kaise aati hai?
13. API key ko secure kaise rakha?
14. Ye project me tune khud kya banaya, aur kya help li? (Imaandaari se bolna)
15. TLDR / Rundown se ye alag kaise hai? (Hinglish + Jobs + Tasks + HIL)

---

## 9. Risks — Imaandaari Se

- News summary ka idea naya nahi hai — TLDR, Rundown pehle se hain. Tera farak sirf Hinglish + Jobs + Tasks + HIL hai, wo README aur demo me saaf dikhna chahiye.
- Real jobs data mushkil hai — scraping fragile hota hai, galat job dikh gayi to bharosa tutega. Isliye job rows ko hamesha NEWS mark karo, opening mat bolo, jab tak official source na ho.
- LLM kabhi kabhi galat summary dega. Isliye Guardrail + Human Approval hatao mat.
- RSS kabhi kabhi down hota hai, ya Google News block karta hai. Isliye fallback aur retry zaroori hai, aur galat news dikhane se behtar hai "aaj news nahi mili" dikhana.
- Agar tu practice programs nahi bhejega, to Din 6 se aage ka LLM wala part mushkil lagega. Pehle Python basics pakke karo.

---

## 10. Agla Step — Aaj Kya Karna Hai

1. `app.py` v3 chalao — Real News mode me 3 interests chuno: AI News, Cricket, UPSC (custom me likho)
2. 2 stories approve karo, final briefing download karo
3. Screenshot bhejo — main check karunga
4. Phir Din 1 ka Research Agent wala practice karenge — RSS kya hai, `feedparser` vs stdlib fallback kaise kaam karta hai

**Files:**
- App: `app.py` (v3 Production — har interest + custom + caching)
- Plan: `PLAN.md`
- Data: `data/sample_news.csv` (sirf seekhne ke liye)
- Requirements: `requirements.txt` (pandas, streamlit, feedparser)
