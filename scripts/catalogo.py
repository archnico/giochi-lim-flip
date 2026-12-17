#!/usr/bin/env python3
"""Verifica il bestiario approvato e genera JavaScript, atlante e ricetta Quaderno."""
import argparse
import hashlib
import io
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'assets/diegoland/canonici/catalogo-runtime.json'
RUNTIME = ROOT / 'diego-bestiario.js'
ATLAS = ROOT / 'docs/bestiario.html'
MENU = 'assets/diegoland/menu-canonico-v2/'
RUNTIME_POOLS = ('cards', 'count', 'reward', 'catch', 'goals')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked_image(path, sha, png=False):
    from PIL import Image
    if digest(path) != sha:
        raise ValueError(f'Checksum non corrispondente: {path}')
    with Image.open(path) as image:
        image.load()
        if png and (max(image.size) > 364 or image.mode != 'RGBA'):
            raise ValueError(f'Formato derivato non valido: {path} ({image.size}, {image.mode})')


def verify(cat):
    entries = {item['id']: item for item in cat['items']}
    if len(entries) != len(cat['items']) or set(entries).intersection(cat['pending']):
        raise ValueError('ID duplicati o animali ancora in attesa già attivi')
    for pool, ids in cat['pools'].items():
        if len(set(ids)) != len(ids) or set(ids) - entries.keys():
            raise ValueError(f'Pool non valido: {pool}')
    for item in entries.values():
        selected = ROOT / (item.get('png') or item['webp'])
        checked_image(selected, item['sha256'], 'png' in item)
        if 'bytes' in item and selected.stat().st_size != item['bytes']:
            raise ValueError(f'Dimensione alterata: {selected}')
        if 'webp_sha256' in item:
            checked_image(ROOT / item['webp'], item['webp_sha256'])
        if 'master' in item:
            checked_image(ROOT / item['master']['path'], item['master']['sha256'])
    return entries


def runtime(cat, entries):
    pools = {p: cat['pools'][p] for p in RUNTIME_POOLS}
    runtime_ids = set(cat['pools']['colori']).union(*map(set, pools.values()))
    data = {}
    for key, item in entries.items():
        if key not in runtime_ids:
            continue
        path = item['png']
        if not path.startswith(MENU):
            raise ValueError(f'Derivato runtime fuori dal menu: {path}')
        category = 'animal' if item['categoria'].startswith('animale') or key == 'conchiglia-01' else 'object'
        data[key] = {'name': item['nome'], 'file': Path(path).stem, 'kind': category}
    # Come nella versione approvata, le voci navigazionali appartengono al bestiario ma non ai pool didattici.
    for key, item in entries.items():
        if key not in data and item.get('png', '').startswith(MENU):
            data[key] = {'name': item['nome'], 'file': Path(item['png']).stem, 'kind': 'object'}
    data = {key: data[key] for key in entries if key in data}
    text = RUNTIME.read_text()
    for name, value in (('data', data), ('pools', pools)):
        payload = json.dumps(value, ensure_ascii=False, separators=(',', ':'))
        text, replacements = re.subn(r'^var ' + name + r'=.*;$', lambda _: f'var {name}={payload};', text, flags=re.M)
        if replacements != 1:
            raise ValueError(f'Blocco dati JS non trovato: {name}')
    return text


def atlas(cat):
    cards = []
    for item in cat['items']:
        src = escape(item.get('webp') or item['png'], quote=True)
        cards.append(f'<article><img src="../{src}" alt=""><h2>{escape(item["nome"])}</h2>'
                     f'<p>{escape(item["categoria"])} · {escape(item["approvazione"])}</p></article>')
    pending = ', '.join(escape(key.replace('-', ' ')) for key in cat['pending'])
    notice = f'Approvati in attesa dell’originale: {pending}. ' if pending else ''
    return ATLAS.read_text().split('</style>', 1)[0] + '</style><h1>Atlante canonico Diego</h1>' + (
        f'<p>{notice}<a href="../assets/diegoland/canonici/catalogo-runtime.json">Catalogo</a></p>'
        '<main>\n' + '\n'.join(cards) + '\n</main></html>\n')


def quaderno(cat, entries, folder):
    recipe = cat['quaderno']
    if set(recipe['animali']) - entries.keys():
        raise ValueError('Animali del Quaderno assenti dal bestiario')
    for name, sha in recipe['sha256_bn'].items():
        checked_image(folder / 'asset' / f'{name}-bn.png', sha)
    return json.dumps(recipe, ensure_ascii=False, indent=2) + '\n'


def derivatives(item, output):
    """Produce varianti senza interpolazione verso l'alto, ritaglio o nuova grafica."""
    from PIL import Image
    if 'master' not in item:
        raise ValueError('Manca un master attestato per ' + item['id'])
    master = ROOT / item['master']['path']
    output.mkdir(parents=True, exist_ok=True)
    sizes, results, products = {}, {}, {}
    with Image.open(master) as image:
        for variant, limit in [('menu', 192), ('esercizio', 364), ('lim', 960), ('stampa', None)]:
            resized = image.copy()
            if limit:
                resized.thumbnail((limit, limit), Image.Resampling.LANCZOS)
            if resized.size not in sizes:
                buffer = io.BytesIO()
                resized.save(buffer, format='PNG', optimize=True)
                data = buffer.getvalue()
                path = output / f'{item["id"]}-{variant}.png'
                products[path] = data
                sizes[resized.size] = {'file': path.name, 'size': resized.size,
                                      'sha256': hashlib.sha256(data).hexdigest()}
            results[variant] = sizes[resized.size]
    products[output / (item['id'] + '-varianti.json')] = (json.dumps(results, indent=2) + '\n').encode()
    for path, data in products.items():
        if path.exists() and path.read_bytes() != data:
            raise FileExistsError(f'Il derivato esiste con contenuto diverso: {path}')
    for path, data in products.items():
        if not path.exists():
            with path.open('xb') as file:
                file.write(data)
    print(json.dumps(results, indent=2))


def verify_archive(folder):
    provenance = json.loads((folder / 'provenienza.json').read_text())
    for name, entry in provenance.items():
        local = Path(entry['asset'])
        if local.name != str(local):
            raise ValueError(f'Percorso non locale per {name}')
        checked_image(folder / local, entry['original_sha256'])
    print(f'Archivio: {len(provenance)} originali verificati')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--archivio', type=Path, help='Originali con provenienza.json (solo verifica)')
    parser.add_argument('--quaderno', type=Path, help='Cartella Quaderno, con asset B/N approvati')
    parser.add_argument('--deriva', metavar='ID')
    parser.add_argument('--out', type=Path, help='Cartella esterna agli originali per nuovi derivati')
    args = parser.parse_args()
    if args.deriva and (not args.out or args.check or args.out.resolve().is_relative_to(ROOT / 'assets')):
        parser.error('--deriva richiede --out fuori dagli asset canonici, senza --check')
    cat = json.loads(CATALOG.read_text())
    entries = verify(cat)
    if args.archivio:
        verify_archive(args.archivio)
    outputs = {RUNTIME: runtime(cat, entries), ATLAS: atlas(cat)}
    if args.quaderno:
        outputs[args.quaderno / 'pesca-e-conta.json'] = quaderno(cat, entries, args.quaderno)
    changed = {p: text for p, text in outputs.items() if not p.exists() or p.read_text() != text}
    if args.check and changed:
        parser.exit(1, 'Rigenerare: ' + ', '.join(p.name for p in changed) + '\n')
    for p, text in changed.items():
        p.write_text(text)
    if args.deriva:
        derivatives(entries[args.deriva], args.out)
    print(f'{len(entries)} voci verificate; in attesa: ' + (', '.join(cat['pending']) or 'nessuna'))


if __name__ == '__main__':
    main()
