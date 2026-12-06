# Din 3 — Guardrail Agent (Trust Score + Date Filter)

**Kal kya hua (Din 2 PASS):** Summarizer ka pattern seekha — pehli line kya hua, dusri line tere liye kyun. Model answers diye gaye.

## Aaj ka kaam — Guardrail

Guardrail ka kaam hai galat / purani / bina source wali news ko rokna, ya uska Trust Score kam karna.

### Trust Score ke rules (app.py me `trust_score()`)
- Source nahi hai: -30
- Date nahi hai: -20
- Original link nahi hai: -10
- Sensational words ("shocking", "you won't believe"): -30
- **Naya Din 3:** Date purani hai
  - 3-7 din purani: -10
  - 7 din se zyada purani: -25

### Date Filter (naya Din 3)
Research ke baad, Real mode me sirf last 7 din ki news rakhte hain:
```python
_dates = pd.to_datetime(picked["date"], errors="coerce", utc=True)
_age_days = (pd.Timestamp.now(tz="UTC") - _dates).dt.total_seconds() / 86400
picked = picked[_age_days.fillna(0) <= 7]
```
- `pd.to_datetime(..., errors="coerce")` — date samajh na aaye to NaT bana deta hai, app crash nahi hota.
- 86400 = 1 din ke seconds (24*60*60).
- Aug 21 wali story 107 din purani thi — ab ye filter se hat jayegi, aur app batayega "Guardrail ne X purani story hata di".

### Kyun 7 din?
Morning briefing ko aaj ki news chahiye, purani nahi. 7 din se zyada purani news subah ki briefing me kaam ki nahi.

## Practice — App me check karo
1. App kholo http://localhost:8501 — Jobs chuno
2. Dekho: kya ab Aug wali story gayab hai? Aur kya upar "Guardrail ne X purani story hata di" dikh raha hai?
3. Kisi story pe Trust Score 100 se kam dikhe to uska Guardrail reason padh — kyun kata?

**Kal (Din 4) — Personalizer + Human Approval:** Ranking kaise hoti hai (Jobs ko +10 boost kyun), aur approve ka flow.
