"""G4: browser tests of the page (Playwright Chromium).

python pipeline/tests/test_page.py [BASE_URL]
Without BASE_URL a local server is started on the repo root.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[3]
CITIES = ["lodz", "warszawa", "krakow", "poznan", "gdansk", "szczecin", "gzm"]
fails, passed = [], []


def check(name, ok, info=""):
    (passed if ok else fails).append(name if ok else f"{name}: {info}")


def wait_ready(pg):
    pg.wait_for_function("document.querySelector('#rosebox svg') && !document.getElementById('status').textContent")


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else None
    srv = None
    if not base:
        srv = subprocess.Popen([sys.executable, "-m", "http.server", "8795", "--directory", str(REPO)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.5)
        base = "http://localhost:8795/kierunki-linii/"
    try:
        run(base)
    finally:
        if srv:
            srv.terminate()
    print(f"{len(passed)} passed")
    print("\n".join("FAIL " + f for f in fails) or "G4 PASS")
    sys.exit(1 if fails else 0)


def run(base):
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 1366, "height": 900}, accept_downloads=True)
        errors = []
        pg = ctx.new_page()
        pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
        pg.on("pageerror", lambda e: errors.append(str(e)))

        # every network x mode x weighting renders without console errors
        for c in CITIES:
            for mode in ("tram", "bus"):
                for w in ("lines", "network", "trips"):
                    errors.clear()
                    pg.goto(f"{base}?city={c}&mode={mode}&w={w}")
                    wait_ready(pg)
                    phi = pg.text_content("#phi")
                    check(f"render {c}/{mode}/{w}", not errors and phi not in ("", "–"), f"{errors} phi={phi}")

        # bar -> map
        pg.goto(f"{base}?city=lodz&mode=tram&w=lines")
        wait_ready(pg)
        pg.hover('#rosebox .bin[data-bin="17"] path[data-i]')
        st = pg.evaluate("""() => { const s = __kl.segs(); const on = s.filter(l => l.options.opacity === 1);
            return {hl: document.getElementById('rosebox').classList.contains('hl'), hover: __kl.S.hover,
                    allOnBin: on.every(l => l._seg[1] === 17), n: on.length, dim: s.filter(l => l.options.opacity < 1).length}; }""")
        check("bar->map highlight", st["hl"] and st["hover"] == 17 and st["allOnBin"] and st["n"] > 0 and st["dim"] > 0, st)
        pg.click('#rosebox .bin[data-bin="17"] path[data-i]')
        pg.mouse.move(5, 5)
        check("click pins", pg.evaluate("__kl.S.pin") == 17 and "170" in pg.text_content("#pin"))
        pg.keyboard.press("Escape")
        check("Esc unpins", pg.evaluate("__kl.S.pin") == -1)
        pg.click('#rosebox .bin[data-bin="17"] path[data-i]')
        pg.click("h1")
        check("click outside unpins", pg.evaluate("__kl.S.pin === -1 && __kl.S.hover === -1 && !document.querySelector('#rosebox').classList.contains('hl')"))
        pg.focus('#rosebox .bin[data-bin="8"]')
        pg.keyboard.press("Enter")
        check("keyboard pin", pg.evaluate("__kl.S.pin") == 8)
        pg.keyboard.press("Escape")

        # map -> bar: hover the middle of a long segment
        pt = pg.evaluate("""() => { const m = __kl.map(); const s = __kl.segs().filter(l => l._ll.length > 2)
              .sort((a, b) => b._seg[2] - a._seg[2])[0]; m.setView(s._ll[1], 16, {animate: false});
              const r = document.getElementById('map').getBoundingClientRect(); const q = m.latLngToContainerPoint(s._ll[1]);
              return {x: r.left + q.x, y: r.top + q.y, bin: s._seg[1]}; }""")
        pg.mouse.move(pt["x"], pt["y"])
        pg.wait_for_timeout(300)
        check("map->bar hover", pg.evaluate("__kl.S.hover") == pt["bin"] and pg.is_visible("#tip"), pt)

        # line filter
        pg.goto(f"{base}?city=lodz&mode=tram&w=lines")
        wait_ready(pg)
        before = pg.text_content("#phi")
        pg.click('.chip[data-line="8"]')
        pg.click('.chip[data-line="10A"]')
        check("filter url", "lines=8,10A" in pg.url, pg.url)
        check("filter phi changes", pg.text_content("#phi") != before)
        pg.fill("#lineSearch", "10")
        check("search narrows", pg.locator(".chip").count() < 10)
        pg.click("#clearLines")
        check("clear filter", "lines=" not in pg.url and pg.locator(".chip").count() >= 26)
        # bus: one colour, filter colours lines
        pg.goto(f"{base}?city=gzm&mode=bus&w=lines")
        wait_ready(pg)
        n_fill = pg.evaluate("new Set([...document.querySelectorAll('#rosebox path[data-i]')].map(p => p.getAttribute('fill'))).size")
        check("bus direction colours", n_fill == 6, n_fill)
        pg.fill("#lineSearch", "1")
        pg.locator(".chip").first.click()
        check("bus filter", "lines=" in pg.url)

        # switching bus -> tram -> bus in place rebuilds the map without errors
        errors.clear()
        for mode in ("tram", "bus", "tram"):
            pg.click(f'#modeSeg button[data-k="{mode}"]')
            pg.wait_for_function(f"__kl.S.mode === '{mode}' && location.search.includes('mode={mode}')")
            pg.wait_for_timeout(300)
        n_tram = pg.evaluate("__kl.segs().length")
        check("mode switch in place", not errors and 0 < n_tram < 5000, (errors, n_tram))

        # hours: slider switches to trips; play advances; pause
        pg.goto(f"{base}?city=lodz&mode=tram&w=lines")
        wait_ready(pg)
        pg.eval_on_selector("#hour", "e => { e.value = 3; e.dispatchEvent(new Event('input', {bubbles: true})); }")
        check("slider -> trips", "w=trips" in pg.url and "h=7" in pg.url and pg.is_visible("#msg"), pg.url)
        check("hour info", "kursów" in pg.text_content("#hourInfo"))
        pg.click('#wSeg button[data-k="lines"]')
        check("weighting clears hour", "h=" not in pg.url)
        pg.click("#playBtn")
        pg.wait_for_timeout(1600)
        h1 = pg.evaluate("__kl.S.h")
        pg.click("#playBtn")
        h2 = pg.evaluate("__kl.S.h")
        pg.wait_for_timeout(900)
        check("play and pause", h1 is not None and h1 >= 5 and pg.evaluate("__kl.S.h") == h2, (h1, h2))
        pg.goto(f"{base}?city=lodz&mode=tram&w=trips&h=0")  # 2 trips on 25.11
        wait_ready(pg)
        check("small sample label", "mała próba" in pg.text_content("#hourInfo"), pg.text_content("#hourInfo"))
        pg.goto(f"{base}?city=lodz&mode=tram&w=trips&h=1")  # no trams at 1:00
        wait_ready(pg)
        check("empty hour", pg.is_visible("#rosebox .empty") and pg.text_content("#phi") == "–")

        # URL: state survives reload, bad values fall back to defaults
        pg.goto(f"{base}?city=gdansk&mode=bus&w=network&lines=XX,4&h=99&lang=pl")
        wait_ready(pg)
        s = pg.evaluate("({city: __kl.S.city, mode: __kl.S.mode, w: __kl.S.w, h: __kl.S.h, lines: [...__kl.S.lines]})")
        check("url parse", s["city"] == "gdansk" and s["mode"] == "bus" and s["w"] == "network" and s["h"] is None
              and "XX" not in s["lines"], s)
        pg.goto(f"{base}?city=nowhere&mode=x&w=y")
        wait_ready(pg)
        check("url defaults", pg.evaluate("[__kl.S.city, __kl.S.mode, __kl.S.w].join()") == "lodz,tram,lines")
        pg.goto(f"{base}?city=poznan&mode=tram&w=network&lines=3")
        wait_ready(pg)
        pg.reload()
        wait_ready(pg)
        check("reload keeps state", pg.evaluate("[__kl.S.city, __kl.S.w, [...__kl.S.lines].join()].join()") == "poznan,network,3")
        pg.click('.mini[data-city="krakow"]')
        wait_ready(pg)
        check("city change clears filter", "lines=" not in pg.url and "w=network" in pg.url and "city=krakow" in pg.url)

        # PL/EN and theme
        pg.click("#langToggleBtn")
        check("english", pg.text_content("h1") == "Which way does the tram run?" and "lang=en" in pg.url)
        pg.click("#langToggleBtn")
        check("polish", pg.text_content("h1") == "W którą stronę jedzie tramwaj?")
        t0 = pg.evaluate("document.documentElement.dataset.theme || ''")
        pg.click("#themeToggleBtn")
        t1 = pg.evaluate("document.documentElement.dataset.theme")
        pg.reload()
        wait_ready(pg)
        check("theme toggle persists", t1 in ("dark", "light") and t1 != t0 and
              pg.evaluate("document.documentElement.dataset.theme") == t1, (t0, t1))

        # PNG export
        pg.goto(f"{base}?city=lodz&mode=tram&w=lines&lines=8,10A&lang=pl")
        wait_ready(pg)
        with pg.expect_download() as dl:
            info = pg.evaluate("__exportPNG()")
        name = dl.value.suggested_filename
        check("png 1080x1350", info["width"] == 1080 and info["height"] == 1350, info)
        check("png name", name == "kierunki_lodz_tram_lines_8-10A_pl.png", name)

        # data error -> message and retry
        ep = ctx.new_page()
        ep.route("**/data/lodz-tram.json", lambda r: r.abort())
        ep.goto(f"{base}?city=lodz&mode=tram")
        ep.wait_for_selector("#retryBtn")
        check("error state", ep.is_visible("#retryBtn"))
        ep.close()

        # mobile 360x800: no horizontal scroll, map at least 60% of the screen height, targets >= 44 px
        m = b.new_context(viewport={"width": 360, "height": 800}, is_mobile=True, has_touch=True)
        mp = m.new_page()
        mp.on("pageerror", lambda e: errors.append(str(e)))
        for q in ("?city=lodz&mode=tram", "?city=gzm&mode=bus&w=network"):
            mp.goto(base + q)
            wait_ready(mp)
            sw = mp.evaluate("document.documentElement.scrollWidth")
            mh = mp.evaluate("document.getElementById('map').getBoundingClientRect().height")
            small = mp.evaluate("""[...document.querySelectorAll('.seg button,.chip,.play,.btn,.mini')]
                .filter(e => e.offsetParent && e.getBoundingClientRect().height < 44).length""")
            check(f"mobile {q}", sw <= 360 and mh >= 0.6 * 800 and small == 0, {"scrollWidth": sw, "map": mh, "small": small})
        mp.tap('#rosebox .bin[data-bin="0"] path[data-i]')
        check("tap pins", mp.evaluate("__kl.S.pin") == 0)
        b.close()


if __name__ == "__main__":
    main()
