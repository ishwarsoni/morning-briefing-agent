# Din 2 — Summarizer Agent (2-line Hinglish summary)

**Kal kya hua (Din 1 PASS):** Research Agent ne real RSS se news la di — The Hindu aur India Today, Trust 100/100. Tune 2 stories approve ki, final briefing ban gayi. Ek kami mili: ek story Aug 2026 ki purani thi — wo Din 3 me date filter se theek hogi.

## Aaj ka kaam — Summarizer Agent

Research Agent sirf news **laata** hai. Summarizer usko **2 line me samjhata** hai, Hinglish me.

### Summarizer kya karta hai?
1. Title + source padhta hai
2. 2-line summary banata hai — pehli line: kya hua, dusri line: tere liye kyun important hai
3. Lamba title chhota karta hai, sensational words hatata hai

### Abhi v1 me kaise hai? (template, LLM nahi)
`app.py` me ye template hai:
- Line 1: title ko saaf karke likhta hai
- Line 2: `WHY_FOR_YOU` dict se — har category ke liye ek line pehle se likhi hai
  - Jobs: "AI Engineer / Intern role se related news hai — opening ho to official site pe check karke apply karna."
  - AI News: "AI field me naya update hai — interview me pooch sakte hain."
  - Cricket: "Cricket update hai — subah ki baat-cheet ke liye."

Ye template hai, isliye har Jobs story pe same line aati hai. Yehi Din 2 ki kami hai — aur yehi aage LLM se theek hogi (Din 8-9, Gemini).

### Code me kahan hai?
`app.py` me `summarize()` jaisa function aur `WHY_FOR_YOU` dict dhoondh. Line numbers apne PC wale app.py me dekh — samajh na aaye to line number bhej, main samjha dunga.

## Practice 1 — 5 minute
Neeche wale 2 titles ka 2-line Hinglish summary **khud likh ke** bhej:
1. "AI jobs boom: are Indian engineering graduates ready? - The Hindu"
2. "AI engineering jobs rise by 51%, Vijayawada sees highest growth - India Today"

Format:
```
1. [pehli line - kya hua]
   Tere liye kyun: [dusri line]
```

## Practice 2 — App me check karo
App kholo http://localhost:8501 — Jobs chuno, 2 stories dekho. Kya dono ki "Tere liye kyun" line same hai? Haan / Nahi bhej. Yehi template ki limit hai jo hum Din 8 me LLM se hatayenge.

## Kal (Din 3) — Guardrail Agent
Trust Score ke rules + date filter (sirf last 7 din ki news), taaki Aug wali purani story dobara na aaye.

**Rule:** Copy-paste mat karna. Apne words me likh, galti hogi to main theek kar dunga.
