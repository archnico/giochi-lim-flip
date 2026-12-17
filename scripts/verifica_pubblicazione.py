#!/usr/bin/env python3
"""Dopo il push: il sito pubblico serve davvero questa versione?

    python3 scripts/verifica_pubblicazione.py                 versione e tutto il codice
    python3 scripts/verifica_pubblicazione.py --tutto         anche immagini e suoni, uno per uno
    python3 scripts/verifica_pubblicazione.py --attendi 600   riprova finche' GitHub Pages ha finito

Legge soltanto indirizzi pubblici, senza dati personali.
"""
import argparse, hashlib, json, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://archnico.github.io/giochi-lim-flip/"
EASY = "https://archnico.github.io/g/"


def get(url):
    separator = "&" if "?" in url else "?"
    request = urllib.request.Request("%s%sv=%d" % (url, separator, time.time_ns()), headers={"User-Agent": "diego-verifica"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def served(relative):
    try:
        local = (ROOT / relative).read_bytes()
        return relative, hashlib.sha256(get(SITE + relative)).hexdigest() == hashlib.sha256(local).hexdigest(), ""
    except Exception as error:
        return relative, False, str(error)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tutto", action="store_true")
    parser.add_argument("--attendi", type=int, default=0, help="secondi per cui attendere la versione nuova")
    args = parser.parse_args()
    wanted = json.loads((ROOT / "versione.json").read_text())["versione"]
    deadline = time.time() + args.attendi
    while True:
        try:
            online = json.loads(get(SITE + "versione.json"))["versione"]
        except Exception as error:
            online = "non leggibile (%s)" % error
        if online == wanted or time.time() >= deadline:
            break
        time.sleep(15)
    print("versione attesa %s - servita %s" % (wanted, online))
    listed = re.findall(r'^ "\./([^"]+)":', (ROOT / "sw.js").read_text(encoding="utf-8"), re.M)
    files = listed if args.tutto else [f for f in listed if "/" not in f]
    files += ["sw.js", "versione.json"]
    with ThreadPoolExecutor(8) as pool:
        different = [(f, why) for f, same, why in pool.map(served, files) if not same]
    print("file confrontati: %d, diversi: %d" % (len(files), len(different)))
    for name, why in different[:20]:
        print("  -", name, why)
    try:
        easy_ok = b"giochi-lim-flip" in get(EASY)
    except Exception:
        easy_ok = False
    print("indirizzo breve %s %s" % (EASY, "porta al sito" if easy_ok else "NON porta al sito"))
    return 0 if online == wanted and not different and easy_ok else 1


if __name__ == "__main__":
    sys.exit(main())
