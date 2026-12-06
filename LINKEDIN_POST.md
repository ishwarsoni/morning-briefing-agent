# LinkedIn Post — Morning Briefing Agent (draft, post karna tumhara kaam hai)

## Post
Subah 7 baje, sirf sabse important stories, apni Hinglish me. ☀️

Maine Morning Briefing Agent banaya — ek multi-agent system jo roz subah meri interests (AI News, Jobs, Cricket...) ki news lata hai, purani aur sensational news hata deta hai, aur 2-line Hinglish summary ke saath Telegram pe bhej deta hai.

Kyun banaya?
TLDR, Rundown, Brief.news jaise apps sabko ek hi newsletter bhejte hain. Koi Hinglish briefing nahi deta, koi India jobs track nahi karta, aur koi news + tasks combine nahi karta.

Kya seekha / kya banaya:
→ 4 agents: Research (real RSS), Guardrail (Trust Score 0-100), Personalizer, Summarizer (Gemini LLM)
→ Human-in-the-Loop: agent suggest karta hai, final approval meri
→ Eval: Gemini 2.63/3 vs template 2.16/3 (19 real stories)
→ 7am auto delivery via GitHub Actions, ₹0 cost (RSS free + Gemini free tier)
→ 18 unit tests, sab pass

Live demo aur code:
🔗 App: https://morning-briefing-agent.streamlit.app/
🔗 GitHub: https://github.com/ishwarsoni/morning-briefing-agent

Agar tumhe bhi apni personal morning briefing chahiye, to repo dekho — feedback welcome hai.

#AI #LLM #MultiAgent #Python #OpenSource #MorningBriefing

---
## Notes (post me mat daalna)
- College ka naam nahi likha (tumhara rule)
- Demo video ka link add karna ho to pehli line ke baad daal dena
- Post karne se pehle ek baar padh lena — koi galti ho to batana
