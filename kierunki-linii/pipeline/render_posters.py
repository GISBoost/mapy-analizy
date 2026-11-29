"""Render the static graphics from poster.html (Playwright Chromium, scale 1) and check them (G5).

    python pipeline/render_posters.py
Writes grafiki/<lang>/*.png, grafiki/<lang>/karuzela_<lang>.pdf and og.png.
"""
import io
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
OUT = ROOT / "grafiki"
SLIDES_45 = ["01_okladka", "02_siatka", "03_ranking", "04_lodz", "05_autobusy", "06_metoda", "lodz_linie"]
SLIDES_916 = ["01_okladka", "02_siatka", "03_ranking", "04_lodz"]
MIN_TEXT_PX = 24

# text boxes: inside the board, inside the safe area, not overlapping each other, at least 24 px
CHECK_JS = """() => {
  const P = window.__poster, out = [];
  const els = [...document.querySelectorAll('[data-text]')].filter(e => !e.parentElement.closest('[data-text]'));
  const boxes = els.map(e => { const r = e.getBoundingClientRect(); return {e, l: r.left, t: r.top, r: r.right, b: r.bottom,
      txt: e.textContent.trim().slice(0, 40)}; });
  for (const x of boxes) {
    if (x.l < 0 || x.t < P.top - 1 || x.r > P.w || x.b > P.h - P.bottom + 1) out.push('outside safe area: ' + x.txt);
    if (x.e.scrollWidth > x.e.clientWidth + 1) out.push('overflows its box: ' + x.txt);
  }
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
    const a = boxes[i], b = boxes[j];
    if (a.l < b.r - 1 && b.l < a.r - 1 && a.t < b.b - 1 && b.t < a.b - 1) out.push('overlap: ' + a.txt + ' / ' + b.txt);
  }
  for (const e of document.querySelectorAll('#board *')) {
    if ([...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && !e.closest('svg')) {
      const fs = parseFloat(getComputedStyle(e).fontSize);
      if (fs < %d) out.push('text below %d px (' + fs + '): ' + e.textContent.trim().slice(0, 30));
    }
  }
  return out;
}""" % (MIN_TEXT_PX, MIN_TEXT_PX)


def save_png(raw, path):
    """Palette PNG: the boards have few colours plus paper grain, a 256-colour palette keeps them small."""
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)


def main():
    srv = subprocess.Popen([sys.executable, "-m", "http.server", "8796", "--directory", str(REPO)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    base = "http://localhost:8796/kierunki-linii/poster.html"
    problems = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            jobs = [(s, "4x5") for s in SLIDES_45] + [(s, "9x16") for s in SLIDES_916]
            for lang in ("pl", "en"):
                (OUT / lang).mkdir(parents=True, exist_ok=True)
                for slide, fmt in jobs:
                    problems += render(b, base, slide, fmt, lang, OUT / lang / f"{fmt}_{slide}.png")
                pages = [Image.open(OUT / lang / f"4x5_{s}.png").convert("RGB") for s in SLIDES_45[:6]]
                pages[0].save(OUT / lang / f"karuzela_{lang}.pdf", save_all=True, append_images=pages[1:], resolution=144)
            problems += render(b, base, "og", "og", "pl", ROOT / "og.png")
            b.close()
    finally:
        srv.terminate()
    for x in problems:
        print("FAIL", x)
    print("G5 auto:", "PASS" if not problems else f"FAIL ({len(problems)})")
    sys.exit(1 if problems else 0)


def render(b, base, slide, fmt, lang, path):
    w, h = {"4x5": (1080, 1350), "9x16": (1080, 1920), "og": (1200, 630)}[fmt]
    pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.goto(f"{base}?slide={slide}&format={fmt}&lang={lang}")
    pg.wait_for_function("window.__posterReady === true", timeout=30000)
    issues = pg.evaluate(CHECK_JS) + errors
    save_png(pg.locator("#board").screenshot(), path)
    pg.close()
    print(f"{path.relative_to(ROOT)}  {len(issues)} issue(s)", flush=True)
    return [f"{path.name}: {x}" for x in issues]


if __name__ == "__main__":
    main()
