#!/usr/bin/env python3
"""Validazione prima del rilascio, con scenari su entrambi i motori quando disponibili."""
import argparse
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from common import LAB, ROOT, engine_binary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine', default='modern', help='modern o flip,modern; motori richiesti')
    parser.add_argument('--against', default=None, help='Commit da cui simulare l’aggiornamento offline')
    parser.add_argument('--rapido', action='store_true', help='Solo controlli mirati, senza suite storica e sessione lunga')
    args = parser.parse_args()
    for engine in args.engine.split(','):
        if engine not in ('modern', 'flip') or not engine_binary(engine)[0]:
            parser.error('Motore richiesto non disponibile: ' + engine)
    out = ROOT / '.lab' / 'out'
    out.mkdir(parents=True, exist_ok=True)
    python = sys.executable
    with tempfile.TemporaryDirectory(prefix='diego-pubblicata-') as previous:
        offline = [python, str(LAB / 'offline.py'), '--engine', args.engine]
        if args.against:
            archive = subprocess.check_output(['git', 'archive', args.against], cwd=ROOT)
            subprocess.run(['tar', '-x', '-C', previous], input=archive, check=True)
            offline += ['--from', previous]
        steps = [
            ('statico', [python, str(LAB / 'static.py')]),
            ('catalogo', [python, 'scripts/catalogo.py', '--check']),
            ('grafica', [python, 'scripts/verifica_grafica.py']),
            ('audio', ['node', 'tests/pregrafismo-audio-20261204.cjs']),
            ('fitness', [python, str(LAB / 'fitness.py'), '--engine', args.engine]),
            ('offline', offline),
        ]
        if not args.rapido:
            steps += [('geometria', [python, str(LAB / 'geometry.py'), '--engine', args.engine, '--viewport',
                                         'lim-1080,flip-dpr2,desktop,telefono-vert,telefono-orizz', '-q']),
                      ('giochi-lim', [python, str(LAB / 'play.py'), '--engine', args.engine, '--rounds', '.28']),
                      ('scacchi-percorso', [python, str(LAB / 'play.py'), '--engine', args.engine, '--game', 'scacchi', '--rounds', '.54', '--out', str(out / 'scacchi')]),
                      ('sessione-lunga', [python, str(LAB / 'play.py'), '--engine', args.engine, '--game', 'sessione', '--out', str(out / 'sessione')])]
            if 'modern' in args.engine.split(','):
                steps.append(('menu-telefono', [python, str(LAB / 'play.py'), '--engine', 'modern', '--game', 'menu',
                                                '--viewport', 'telefono-vert,telefono-orizz', '--out', str(out / 'telefono')]))
                steps += [(test.stem, [python, str(test)] + (['ci'] if test.stem.startswith('spaziatura') else []))
                          for test in sorted(ROOT.glob('tests/*.py'))]
        failed = []
        for name, command in steps:
            started = time.monotonic()
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
            log = out / ('run-' + name + '.log')
            log.write_text(result.stdout + result.stderr)
            summary = (result.stdout.strip().splitlines() or result.stderr.strip().splitlines() or [''])[-1]
            print(f'{"FAIL" if result.returncode else "PASS"} {name:36s} {time.monotonic()-started:4.0f}s  {summary[:100]}', flush=True)
            if result.returncode:
                failed.append(name)
                print(f'  Dettagli: {log.relative_to(ROOT)}', flush=True)
    print(f'COLLAUDO: {len(steps)} passi, {len(failed)} falliti', flush=True)
    return int(bool(failed))


if __name__ == '__main__':
    raise SystemExit(main())
