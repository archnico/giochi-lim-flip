#!/usr/bin/env python3
"""Layout audit of every screen on every viewport, on the Flip engine and on a current one.

With both engines available it also reports *parity*: controls and pictures that are not
where the current engine puts them, i.e. CSS that Samsung Tizen silently ignores.
"""
import argparse, json, sys, time
from pathlib import Path
from common import *  # noqa

RECTS_JS = """(function(){var seen={},out={};
Array.prototype.forEach.call(document.querySelectorAll('button,a[href],summary,img,.slot,.pair-tile,.diego-menu-card'),function(e){
 var r=e.getBoundingClientRect(),s=getComputedStyle(e);if(r.width<2||r.height<2||s.visibility==='hidden')return;
 var k=e.tagName.toLowerCase()+(e.id?'#'+e.id:e.getAttribute('class')?'.'+e.getAttribute('class').split(' ')[0]:'');
 seen[k]=(seen[k]||0)+1;out[k+'['+seen[k]+']']=[Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]});return out})()"""


# Tizen only runs on the board: phone-sized results on that engine are information, not failures.
ON_THE_BOARD = ("lim-1080", "lim-4k", "flip-dpr2", "desktop", "tablet")


def options_for(name, width, height):
    # Finger targets: 60px on the board and desktop, 44px on tablets and phones (platform guidance), 36 on a phone held sideways.
    board = width >= 1280  # at 960x540 (density 2) a CSS pixel is ~1.3mm on the 55" board: 44px is already 56mm
    return {"min": 60 if board else 44 if min(width, height) >= 500 else 36, "spacing": True,
            "smallOk": name in ("crediti", "diagnostica", "offline", "test-lim", "prova-suoni")}


def run(engine, viewports, screens, out, shots, root):
    target = Target(engine, root)
    browser = Browser(engine, 1920, 1080)
    browser.on_new_document(NO_WORKER)
    browser.on_new_document(SEED_JS % 20261216)
    results = []
    try:
        for vp in viewports:
            width, height = VIEWPORTS[vp]
            browser.viewport(width, height)
            for name, page, action in SCREENS:
                if screens and name not in screens:
                    continue
                browser.errors, rects = [], {}
                try:
                    browser.go(target.url(page), 60)
                    browser.js("localStorage.clear()")
                    browser.go(target.url(page), 100)
                    if action:
                        browser.js(action)
                    browser.settle(300)
                    found = browser.js(AUDIT_JS + "(%s)" % json.dumps(options_for(name, width, height)))
                    rects = browser.js(RECTS_JS)
                    defects = found["defects"] + sorted(set("ERRORE-JS " + e for e in browser.errors))
                    if found["targets"] == 0:
                        defects.append("VUOTA nessun comando visibile")
                    if shots:
                        browser.screenshot(out / "shots" / engine / vp / (name + ".png"))
                except Exception as error:
                    defects = ["LABORATORIO %s" % str(error)[:200]]
                results.append({"engine": engine, "viewport": vp, "screen": name, "defects": defects, "rects": rects,
                                "informative": engine == "flip" and vp not in ON_THE_BOARD})
    finally:
        browser.close()
        target.close()
    return results


def parity(results, tolerance=8):
    by_key = {}
    for r in results:
        by_key.setdefault((r["viewport"], r["screen"]), {})[r["engine"]] = r["rects"]
    found = []
    for (vp, screen), engines in sorted(by_key.items()):
        if len(engines) < 2:
            continue
        flip, modern = engines["flip"], engines["modern"]
        different = []
        for key, box in modern.items():
            other = flip.get(key)
            if other is None:
                different.append("%s assente" % key)
            elif max(abs(a - b) for a, b in zip(box, other)) > tolerance:
                different.append("%s flip=%s moderno=%s" % (key, other, box))
        if different:
            found.append({"viewport": vp, "screen": screen, "differences": different})
    return found


def compare(now, before, tolerance=2):
    """Regression view against an earlier run: same seed, so any movement is a change of the code."""
    earlier = {(r["engine"], r["viewport"], r["screen"]): r for r in before}
    moved = {}
    for r in now:
        old = earlier.get((r["engine"], r["viewport"], r["screen"]))
        if not old:
            continue
        keys = [k for k in set(old["rects"]) | set(r["rects"])
                if k not in r["rects"] or k not in old["rects"] or max(abs(a - b) for a, b in zip(r["rects"][k], old["rects"][k])) > tolerance]
        if keys:
            moved.setdefault((r["engine"], r["screen"]), []).append("%s:%d" % (r["viewport"], len(keys)))
    for (engine, screen), where in sorted(moved.items()):
        print("CAMBIATO %s %-18s %s" % (engine, screen, " ".join(where)))
    print("CONFRONTO: %d coppie motore/schermata con posizioni o misure cambiate" % len(moved))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", default="flip,modern")
    parser.add_argument("--viewport", default=",".join(VIEWPORTS))
    parser.add_argument("--screen", default="")
    parser.add_argument("--root", default=str(ROOT), help="tree to measure (e.g. a baseline snapshot)")
    parser.add_argument("--out", default=str(ROOT / ".lab" / "out" / "geometry"))
    parser.add_argument("--shots", action="store_true")
    parser.add_argument("--compare", default="", help="directory of an earlier run: list what moved or changed size")
    parser.add_argument("-q", "--quiet", action="store_true")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    screens = [s for s in args.screen.split(",") if s]
    results, skipped = [], []
    for engine in args.engine.split(","):
        if not engine_binary(engine)[0]:
            skipped.append(engine)
            continue
        started = time.time()
        results += run(engine, args.viewport.split(","), screens, out, args.shots, args.root)
        print("# %s: %.0fs" % (engine, time.time() - started), flush=True)
    mismatches = parity(results)
    if args.compare:
        compare(results, json.loads((Path(args.compare) / "geometry.json").read_text()))
    (out / "geometry.json").write_text(json.dumps(results, indent=1, ensure_ascii=False))
    (out / "parity.json").write_text(json.dumps(mismatches, indent=1, ensure_ascii=False))
    bad = [r for r in results if r["defects"] and not r["informative"]]
    noted = [r for r in results if r["defects"] and r["informative"]]
    if not args.quiet:
        for r in bad:
            print("%s %s %s: %s" % (r["engine"], r["viewport"], r["screen"], " | ".join(r["defects"][:4]) + (" (+%d)" % (len(r["defects"]) - 4) if len(r["defects"]) > 4 else "")))
        for m in mismatches:
            print("PARITA %s %s: %d elementi, es. %s" % (m["viewport"], m["screen"], len(m["differences"]), m["differences"][0]))
    print("GEOMETRIA: %d combinazioni, %d con difetti, %d difetti; %d schermate diverse tra i motori%s" % (
        len(results), len(bad), sum(len(r["defects"]) for r in bad), len(mismatches),
        "" if not skipped else " (motori non disponibili: %s)" % ",".join(skipped)))
    if noted:
        print("INFORMATIVE (motore Tizen su formati da telefono): %d combinazioni" % len(noted))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
