#!/usr/bin/env python3
"""Audit grafico e tecnico di Diego: asset locali, logo, home, pagine e cache offline."""
from __future__ import annotations
from html.parser import HTMLParser
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
import json
from hashlib import sha256
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
errors: list[str] = []
checks = 0


def verify(ok: bool, message: str):
    global checks
    checks += 1
    if not ok:
        errors.append(message)


class Resources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs: list[str] = []
        self.scripts: list[str] = []
        self.script_content: list[str] = []
        self.inside = False

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if tag in ("img", "link", "script", "source"):
            v = props.get("src") or (props.get("href") if tag == "link" else None)
            if v:
                self.refs.append(v)
        if tag == "script" and "src" not in props and props.get("type", "") not in ("application/ld+json", "application/json"):
            self.inside = True
            self.script_content = []

    def handle_data(self, data):
        if self.inside:
            self.script_content.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.inside:
            self.scripts.append("".join(self.script_content))
            self.inside = False


def local(ref: str):
    url = urlsplit(ref)
    if url.scheme or url.netloc or not url.path or url.path.startswith("/"):
        return None
    return url.path

# Ogni schermata HTML ha riferimenti locali e script validi.
for html in ROOT.glob("*.html"):
    p = Resources()
    p.feed(html.read_text(encoding="utf-8"))
    for ref in p.refs:
        resource = local(ref)
        if resource:
            verify((html.parent / resource).is_file(), f"{html.name}: risorsa mancante {ref}")
    for i, source in enumerate(p.scripts):
        with NamedTemporaryFile("w", encoding="utf-8", suffix=".js") as tmp:
            tmp.write(source)
            tmp.flush()
            result = subprocess.run(["node", "--check", tmp.name], capture_output=True, text=True)
            verify(result.returncode == 0, f"{html.name}: JS inline #{i}: {result.stderr.strip()[:150]}")

# Gli asset CSS referenziati restano sullo stesso sito.
for css in ROOT.glob("*.css"):
    text = css.read_text(encoding="utf-8")
    for match in re.finditer(r"""url\(\s*(?:(['"])(.*?)\1|([^)'"\s]+))\s*\)""", text):
        raw = match[2] if match[1] else match[3]
        res = local(raw.strip())
        if res:
            verify((css.parent / res).is_file(), f"{css.name}: immagine CSS mancante {raw}")
for js in ROOT.glob("*.js"):
    result = subprocess.run(["node", "--check", str(js)], capture_output=True, text=True)
    verify(result.returncode == 0, f"{js.name}: JS non valido: {result.stderr.strip()[:150]}")

# Tutti gli SVG del kit marino devono avere coordinate e parse validi.
icons = sorted((ROOT / "assets/diegoland/vettori").glob("*.svg"))
verify(len(icons) >= 19, f"Kit marino incompleto: {len(icons)}")
for svg in icons:
    try:
        node = ET.parse(svg).getroot()
        verify(node.attrib.get("viewBox") == "0 0 256 256", f"{svg.name}: viewBox irregolare")
    except ET.ParseError as exc:
        verify(False, f"{svg.name}: SVG malformato: {exc}")

# Originali storici approvati: i derivati possono evolvere, queste impronte no.
originals = {
    'squalo-giaguaro-nuoto.webp': 'b4b669d28bb3410b8176dba50446fee9aa06abde9e34aa31fda2ee6837ca4cc8',
    'squalo-giaguaro-virata.webp': '897befb90f39f6aa2f842df3b96fe591f781c0e46cf94128829c71f843929d82',
    'stella-marina-canonica.webp': 'dfa540c7822cbb26279de8cf7bf31ab195bcc8e9fc27978d33565c34ea88ef0a',
    'polpo-canonico.webp': '37ce13cccf5519b5a28d7a3bf310e288bb65955874cb0e1b80f074039992e560',
    'pesce-canonico.webp': 'a93b3781bb7eddd314550252f0f767ec3d2735d8e6715801b9c614bce7aa96b4',
    'chitarra-canonica.webp': '708a69a2db5c491e8dee4248998832ac14f622d894540d0cbea52a4f31e50b7e',
    'salvagente-canonico.webp': 'da5fdcc2aa66b4e73ffd4b7436b6c731ac3f1e682e37698e4c431748a2342464',
    'belafonte-canonica.webp': '9a49b0ff64361e31c7c5fba4958e8beef8e3e005aedba1374ebfa2601393d57f',
    'esploratore-canonico.webp': '7dfdd995af8ea3538c08511fbcc00fdb2d0e911326c9ebdd2d0afafb0ee2887b',
}
for name, checksum in originals.items():
    item = ROOT / 'assets/diegoland' / name
    verify(item.is_file() and sha256(item.read_bytes()).hexdigest() == checksum,
           'Originale assente o alterato: ' + name)

worker = (ROOT / 'sw.js').read_text(encoding='utf-8')
manifest = re.search(r'var FILES=(\{.*?\});', worker, re.S)
verify(manifest is not None, 'Manifest offline assente')
if manifest:
    files = json.loads(manifest[1])
    for name, checksum in files.items():
        item = ROOT / name
        verify(item.is_file() and sha256(item.read_bytes()).hexdigest() == checksum,
               'Risorsa offline assente o alterata: ' + name)

print(f'Diego — {checks} controlli grafici e di integrità, {len(errors)} problemi')
for error in errors:
    print(' -', error)
sys.exit(1 if errors else 0)
