#!/usr/bin/env python3
"""Genera il manifest offline dagli ingressi pubblici e dalle famiglie di URL dinamici."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
BEGIN = '// --- generato da scripts/rilascia.py ---'
END = '// --- fine ---'
# Non includere le alternative storiche a uno stesso formato solo perché esistono.
DYNAMIC = (
    'assets/habitat/*.webp', 'assets/parole/*.mp3', 'assets/suoni/*.wav',
    'assets/diegoland/menu-canonico-v2/*.png', 'assets/diegoland/carta-v1/colori/*.png',
    'assets/icons/kit-v2/traccia-*', 'assets/diegoland/canonici/parole/*.webp',
    'assets/icons/app-*.png',
)
ASSET = re.compile(r'assets/[A-Za-z0-9_./-]+\.(?:png|webp|jpe?g|svg|wav|mp3|json)\b')


def as_json(data):
    return json.dumps(data, ensure_ascii=True, sort_keys=True, indent=1)


def release():
    worker = ROOT / 'sw.js'
    _, tail = worker.read_text().split(END, 1)
    pages = [*ROOT.glob('*.html'), ROOT / 'docs/bestiario.html']
    # Tutti i CSS/JS caricati, compresi gli import CSS e gli script del docente.
    candidates = [*ROOT.glob('*.css'), *(p for p in ROOT.glob('*.js') if p != worker)]
    used = set(pages) | {ROOT / 'manifest.webmanifest', ROOT / 'assets/diegoland/canonici/catalogo-runtime.json', ROOT / 'diego-runtime.js', ROOT / 'diego-audio.js'}
    while True:
        text = '\n'.join(p.read_text() for p in sorted(used) if p.suffix != '.json')
        extra = {p for p in candidates if re.search(r'(?<![\w.-])' + re.escape(p.name) + r'\b', text)} - used
        if not extra:
            break
        used.update(extra)
    used.update(ROOT / ref for ref in ASSET.findall(text))
    for glob in DYNAMIC:
        used.update(p for p in ROOT.glob(glob) if p.is_file())
    assets = json.loads((ROOT / 'scripts/asset-aliases.json').read_text())
    aliases = {}
    for old, entry in assets.items():
        target = ROOT / entry['path']
        if (ROOT / old).exists() or hashlib.sha256(target.read_bytes()).hexdigest() != entry['sha256']:
            raise ValueError(f'Alias non identico o ancora presente: {old}')
        aliases['./' + old] = './' + entry['path']
    files = {'./' + p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in sorted(used)}
    digest = hashlib.sha256((as_json(files) + as_json(aliases) + tail).encode()).hexdigest()[:16]
    stamp = {'versione': digest, 'file': len(files), 'bytes': sum(p.stat().st_size for p in used)}
    output = f"{BEGIN}\nvar VERSION='{digest}';\nvar FILES={as_json(files)};\nvar ALIASES={as_json(aliases)};\n{END}{tail}"
    return stamp, {worker: output, ROOT / 'versione.json': as_json(stamp) + '\n'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    stamp, outputs = release()
    changes = {p: text for p, text in outputs.items() if not p.exists() or p.read_text() != text}
    print('{versione}: {file} file offline, {bytes} byte'.format(**stamp))
    if args.check and changes:
        print('Da rigenerare: ' + ', '.join(p.name for p in changes))
        return 1
    for p, text in changes.items():
        p.write_text(text)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
