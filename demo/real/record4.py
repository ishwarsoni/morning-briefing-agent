"""Video v4 — PROPER screen recording (Playwright record_video, real mouse/typing).
Screenshot slideshow NAHI — poora browser session video me record hota hai.
Loading waits (Streamlit rerun + Gemini) post me cut honge; timeline.jsonl me
har event ka time likha jata hai taaki edit me cut points mil sakein.
Run: python demo\\real\\record4.py  (stdout -> record4_py.log via .bat)
Output: demo\\real\\rec4\\<random>.webm + timeline.jsonl
"""
import json, os, sys, time
from playwright.sync_api import sync_playwright

OUTDIR = "demo\\real\\rec4"
os.makedirs(OUTDIR, exist_ok=True)
T0 = time.time()
TL = open(os.path.join(OUTDIR, "timeline.jsonl"), "w", encoding="utf-8")

def log(event, **kw):
    rec = {"event": event, "t": round(time.time() - T0, 2)}
    rec.update(kw)
    print(json.dumps(rec), flush=True)
    TL.write(json.dumps(rec) + "\n"); TL.flush()

BASE = "http://localhost:8501"

def body_has(page, text, timeout=150):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            if text in page.evaluate("() => document.body.innerText"):
                return True
        except Exception:
            pass
        time.sleep(2)
    return False

def settled(page, timeout=150):
    """Stories dikh rahe hon aur Gemini spinner khatam ho gaya ho."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            txt = page.evaluate("() => document.body.innerText")
            if "Open original news" in txt and "is writing summaries" not in txt:
                return True
        except Exception:
            pass
        time.sleep(2)
    return False

def scroll_to(page, text):
    page.evaluate("""(t) => {
      const els = [...document.querySelectorAll('*')].filter(e => e.children.length === 0 && e.textContent.includes(t));
      if (els.length) els[0].scrollIntoView({block: 'center'});
    }""", text)

def click_button(page, text):
    """Button ko REAL mouse click (center coordinates)."""
    box = page.evaluate("""(t) => {
      const b = [...document.querySelectorAll('button')].find(x => (x.textContent || '').includes(t));
      if (!b) return null;
      const r = b.getBoundingClientRect();
      return {x: r.left + r.width / 2, y: r.top + r.height / 2};
    }""", text)
    if not box:
        log("button-not-found", text=text)
        return False
    page.mouse.click(box["x"], box["y"])
    return True

def click_selectbox(page, which):
    """which: 'lang' (pehla selectbox) ya 'add' (Add category wala). Real mouse click."""
    box = page.evaluate("""(w) => {
      const boxes = [...document.querySelectorAll('div[data-testid="stSelectbox"]')];
      let sb = null;
      if (w === 'lang') sb = boxes[0];
      else sb = boxes.find(b => (b.textContent || '').includes('Add category')) || boxes[1];
      if (!sb) return null;
      const r = sb.getBoundingClientRect();
      return {x: r.left + r.width / 2, y: r.top + r.height / 2};
    }""", which)
    if not box:
        log("selectbox-not-found", which=which)
        return False
    page.mouse.click(box["x"], box["y"])
    return True

def click_unchecked_approve(page):
    """Pehle unchecked Approve checkbox par REAL mouse click (scroll karke)."""
    pt = page.evaluate("""() => {
      const labels = [...document.querySelectorAll('label')].filter(l => l.textContent.includes('Approve:'));
      for (const l of labels) {
        const inp = l.querySelector('input[type="checkbox"]');
        if (inp && !inp.checked) {
          l.scrollIntoView({block: 'center'});
          const r = l.getBoundingClientRect();
          return {x: r.left + 14, y: r.top + r.height / 2};
        }
      }
      return null;
    }""")
    if not pt:
        log("approve-not-found")
        return False
    time.sleep(1)
    page.mouse.click(pt["x"], pt["y"])
    return True

with sync_playwright() as p:
    log("start")
    b = p.chromium.launch(channel="chrome", args=["--window-size=1280,720"])
    ctx = b.new_context(viewport={"width": 1280, "height": 720},
                        record_video_dir=OUTDIR,
                        record_video_size={"width": 1280, "height": 720})
    pg = ctx.new_page()
    pg.goto(BASE, timeout=60000)
    body_has(pg, "Morning Briefing Agent", 150)
    log("loaded")
    time.sleep(2)

    # S1: top + Real News mode (audio 9.40s) — hold, mouse neeche le jao
    log("s1-start")
    pg.mouse.move(640, 500)
    time.sleep(3)
    pg.mouse.move(640, 620)
    time.sleep(4)
    log("s1-end")

    # S2: language dropdown kholo (audio 4.52s)
    log("s2-start")
    click_selectbox(pg, "lang")
    time.sleep(3)
    pg.keyboard.press("Escape")
    time.sleep(1)
    log("s2-end")

    # S3: interest add — Startups (audio 6.80s), phir rerun settle ka wait (cut hoga)
    log("s3-start")
    scroll_to(pg, "Choose your interests")
    time.sleep(1)
    click_selectbox(pg, "add")
    time.sleep(1)
    pg.keyboard.type("Startups", delay=80)
    time.sleep(1)
    pg.keyboard.press("Enter")
    time.sleep(1)
    click_button(pg, "Add")
    log("s3-clicked")
    settled(pg, 150)
    log("s3-settled")
    time.sleep(2)

    # S4: custom topic UPSC (audio 3.80s), phir settle (cut hoga)
    log("s4-start")
    pg.evaluate("""() => {
      const inp = document.querySelector('input[placeholder="UPSC"]');
      if (inp) inp.scrollIntoView({block: 'center'});
    }""")
    time.sleep(1)
    pg.evaluate("""() => {
      const inp = document.querySelector('input[placeholder="UPSC"]');
      if (inp) { inp.focus(); inp.click(); }
    }""")
    pg.keyboard.type("UPSC", delay=80)
    pg.keyboard.press("Enter")
    log("s4-typed")
    settled(pg, 150)
    log("s4-settled")
    time.sleep(2)

    # S5: slider + LLM checkbox dikhao (audio 7.24s) — slider track par click (value 10)
    log("s5-start")
    scroll_to(pg, "Maximum stories?")
    time.sleep(1)
    pg.evaluate("""() => {
      const s = document.querySelector('[role="slider"]');
      if (s) s.scrollIntoView({block: 'center'});
    }""")
    time.sleep(1)
    box = pg.evaluate("""() => {
      const s = document.querySelector('[role="slider"]');
      if (!s) return null;
      const r = s.getBoundingClientRect();
      return {x: r.right - 5, y: r.top + r.height / 2};
    }""")
    if box:
        pg.mouse.click(box["x"], box["y"])
        log("s5-slider-clicked")
        time.sleep(2)
    pg.mouse.move(640, 500)
    time.sleep(4)
    log("s5-end")

    # S6+S7: stories dikhao, dheere scroll karo (audio 6.72 + 8.52 = 15.24s)
    log("s6-start")
    scroll_to(pg, "Open original news")
    time.sleep(3)
    pg.mouse.wheel(0, 500)
    time.sleep(3)
    log("s7-start")
    pg.mouse.wheel(0, 500)
    time.sleep(3)
    pg.mouse.wheel(0, -400)
    time.sleep(3)
    log("s7-end")

    # S8: 2 stories approve karo (audio 5.28s) — har click ke baad settle (cut hoga)
    log("s8-start")
    for i in range(2):
        click_unchecked_approve(pg)
        log(f"s8-approve{i+1}-clicked")
        settled(pg, 150)
        log(f"s8-approve{i+1}-settled")
        time.sleep(1)
    log("s8-end")

    # S9: Final briefing banao (audio 7.24s)
    log("s9-start")
    scroll_to(pg, "Build final briefing")
    time.sleep(1)
    click_button(pg, "Build final briefing")
    log("s9-clicked")
    body_has(pg, "Your final briefing", 150)
    log("s9-settled")
    scroll_to(pg, "Your final briefing")
    time.sleep(3)
    log("s9-end")

    # S10: LLMOps Dashboard kholo (audio 8.24s)
    log("s10-start")
    pg.evaluate("""() => {
      const s = [...document.querySelectorAll('summary')].find(e => (e.textContent || '').includes('LLMOps Dashboard'));
      if (s) { s.scrollIntoView({block: 'center'}); s.click(); }
    }""")
    time.sleep(3)
    scroll_to(pg, "LLMOps Dashboard")
    time.sleep(4)
    log("s10-end")

    video_path = pg.video.path() if pg.video else None
    ctx.close()
    b.close()
    log("done", video=str(video_path))
    TL.close()
