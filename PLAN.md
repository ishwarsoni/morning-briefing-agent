# Morning Briefing Agent — Starter Plan (Multi-Agent / HIL se)

**Problem (roz ka, par log realize nahi karte):** Subah har koi AI news, jobs aur apne din ka plan alag-alag apps me dhoondhta hai — 15 minute sirf apps kholne me nikal jate hain, aur phir bhi kuch kaam ka miss ho jata hai.

Deep research (6 Dec 2026, 6 apps — TLDR AI, The Rundown AI, Brief.news, Particle, Briefly, Gemini Daily Brief) me ye gaps mile, jo koi app solve nahi karta:
1. **Koi Hinglish briefing nahi** — sab English only hain. Particle me Hindi UI hai, par Hinglish news briefing nahi.
2. **Koi India jobs / internships track nahi karta** — Gemini sirf Gmail me aaye recruiter mail dikhata hai, wo jobs news nahi hai.
3. **News + calendar / tasks koi combine nahi karta** — Gemini calendar/Gmail karta hai par news nahi deta, aur wo US-only hai, India me confirmed nahi.
4. **Sach me personalised koi nahi** — TLDR, Rundown aur Briefly sabko same issue bhejte hain. Brief.news sirf topic chunta hai, Particle feed hai, bounded briefing nahi.
5. **Kisi ki accuracy audit nahi hai** — sab "AI can make mistakes" likh ke chhod dete hain.

Matlab: ye wahi daily, har-insaan ka issue hai jo user ne bola tha — "regularly har insaan ke issue ho, jaha implement karke kaam easy ya automate kar sake" — aur ye Multi-Agent wala hai, jo interview me sabse zyada puche ja rahe hain.

**Ye project kya karega (v1, 5 din):**
4 agents mil ke kaam karte hain, aur human (tu) approve karta hai — yehi Human-in-the-Loop hai:
1. **Research Agent** — interest ke hisab se news chunta hai (AI News, Jobs/Internships, Tech), source aur date check karta hai
2. **Summarizer Agent** — har story ka 2-line Hinglish summary banata hai, "Tere liye kyun" line ke saath
3. **Guardrail Agent** — fact-check flag lagata hai: source hai ya nahi, number/date clear hai ya nahi, sensational claim to nahi — aur Trust Score 0-100 deta hai
4. **Personalizer Agent** — tere interest + aaj ke 3 tasks ke hisab se rank karta hai, sirf sabse important stories rakhta hai (3-10) — "Done for today" wala finish line

Human approval: har story ke saamne Approve tick hai. Sirf approved stories final briefing me aati hain. Bina approve ke kuch final nahi hota.

**Kyun unique hai:** Ye OncoLink (RAG) ka duplicate nahi hai. OncoLink ek document se jawab dhoondhta hai. Ye 4 agents ka pipeline hai + Guardrails + Hinglish + Jobs + Tasks — jo 6 researched apps me se koi ek saath nahi karta. Interview me tu ye bol sakta hai: "RAG bana liya, ab Multi-Agent + HIL banaya, kyunki single agent se briefing reliable nahi hoti."

**Kyun tere skills se match karta hai:** Python + Pandas + Streamlit. v1 me koi LLM API key nahi chahiye — summary template + rule-based hai, isliye tu interview me har step explain kar sakta hai. Baad me real LLM summary jud sakta hai.

**Important, imaandari se:**
- Ye v1 demo hai — news real-time fetch nahi karta. `data/sample_news.csv` me 12 sample stories hain, khud banayi hui, seekhne ke liye. Inhe real news ya real job opening mat samajhna — job wali rows bhi SAMPLE hain, apply karne se pehle official site check karna.
- Summary template-based hai, LLM summary nahi hai. Guardrail bhi rule-based check hai, full fact-check nahi hai. Isliye human approval zaroori hai.
- Real news ke liye v2 me RSS / news API judna padega, aur tab cost + rate limit bhi dekhna padega (LLMOps wala part).

**Kharcha — ₹0 se start (tere sawal ke hisab se):**
- News lane ka kharcha ₹0 — RSS free hai (Google News RSS, TechCrunch, TOI, The Hindu). NewsAPI mat lena, paid $449/month hai aur free wala 24 ghante purana deta hai.
- AI summary ka kharcha — v1 me ₹0 hai, kyunki summary template-based hai, koi API key nahi chahiye. v2 me Gemini 2.5 Flash free tier best hai (paid rate $0.30 input / $2.50 output per 1M tokens). GPT-4o-mini se 1 user ka ~₹15/month aayega, Multi-Agent me 3x bhi karo to ~₹45/month.
- Hosting ₹0 — Streamlit Cloud free hai starting me. Vercel pe Streamlit nahi chalega — Vercel static / Next.js ke liye hai, Streamlit ko hamesha chalne wala Python server chahiye, jo Streamlit Cloud deta hai.
- **WhatsApp delivery:** pehle email/web wala version banao. WhatsApp Cloud API official tarika hai, par Marketing message ₹0.86/message padega aur briefing 2-3 tukdo me jayegi, to 100 users pe ~₹2,600/month + AI kharcha ho jayega. Demo ke liye Telegram / WhatsApp jugaad free hai, par product ke liye Cloud API tabhi lena jab users badhen. Isliye WhatsApp v2 me hai, v1 me nahi.

**5 din ka plan:**
- Din 1: Research Agent — interest filter + source/date check samajhna
- Din 2: Summarizer Agent — 2-line Hinglish summary ka template banana
- Din 3: Guardrail Agent — Trust Score ke rules (source, date, number, sensational words)
- Din 4: Personalizer + Human Approval — ranking + approve tick + final briefing
- Din 5: Streamlit UI polish + GitHub README + 2-line summary (Ajita / Bits ko dikhane ke liye)

**Kaise chalaye:**
```
pip install -r requirements.txt
streamlit run app.py
```

**Aage kya (v2, jab v1 chal jaye):**
- Real RSS feed (AI news + jobs) se subah 7 baje auto briefing
- LLM summary (jab API key ho) + Eval — 20 stories pe summary quality score karna
- LLMOps dashboard — per briefing kitna time / kitna cost laga
- Calendar / Gmail read (sirf teri permission se) — Gemini wali kami ko sahi tarike se bharna
