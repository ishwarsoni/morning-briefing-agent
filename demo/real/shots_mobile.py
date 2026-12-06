"""Mobile viewport check — 390x844 (iPhone-ish) par app ke screenshots lo.
Run: python demo\\real\\shots_mobile.py  (stdout -> shots_mobile_py.log via .bat)
Output: demo\\real\\mobile\\m_*.png
"""
import os, time
from playwright.sync_api import sync_playwright

OUT = "demo\\real\\mobile"
os.makedirs(OUT, exist_ok=True)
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

def shot(page, name):
    page.screenshot(path=os.path.join(OUT, name))
    print(f"shot {name} OK", flush=True)

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    pg = b.new_page(viewport={"width": 390, "height": 844},
                    user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
                    is_mobile=True, has_touch=True)
    pg.goto(BASE, timeout=60000)
    body_has(pg, "Morning Briefing Agent", 150)
    time.sleep(2)
    shot(pg, "m_top.png")
    scroll_to(pg, "Choose your interests")
    time.sleep(1)
    shot(pg, "m_order.png")
    scroll_to(pg, "Maximum stories?")
    time.sleep(1)
    shot(pg, "m_controls.png")
    settled(pg, 150)
    scroll_to(pg, "Open original news")
    time.sleep(1)
    shot(pg, "m_stories.png")
    # 1 story approve karo (real mouse tap)
    pt = pg.evaluate("""() => {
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
    if pt:
        time.sleep(1)
        pg.mouse.click(pt["x"], pt["y"])
        settled(pg, 150)
        time.sleep(1)
    scroll_to(pg, "Build final briefing")
    time.sleep(1)
    box = pg.evaluate("""() => {
      const b = [...document.querySelectorAll('button')].find(x => (x.textContent || '').includes('Build final briefing'));
      if (!b) return null;
      const r = b.getBoundingClientRect();
      return {x: r.left + r.width / 2, y: r.top + r.height / 2};
    }""")
    if box:
        pg.mouse.click(box["x"], box["y"])
        body_has(pg, "Your final briefing", 150)
        scroll_to(pg, "Your final briefing")
        time.sleep(2)
        shot(pg, "m_final.png")
    pg.evaluate("""() => {
      const s = [...document.querySelectorAll('summary')].find(e => (e.textContent || '').includes('LLMOps Dashboard'));
      if (s) { s.scrollIntoView({block: 'center'}); s.click(); }
    }""")
    time.sleep(2)
    scroll_to(pg, "LLMOps Dashboard")
    time.sleep(1)
    shot(pg, "m_llmops.png")
    b.close()
    print("MOBILE-SHOTS-DONE", flush=True)
