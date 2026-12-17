#!/usr/bin/env python3
"""Static checks: missing files, duplicates, orphans, and code Samsung Tizen 5 cannot run."""
import hashlib, json, re, subprocess, sys
from html.parser import HTMLParser
from pathlib import Path
from common import *  # noqa

PAGES = sorted(ROOT.glob("*.html"))
STYLES = sorted(ROOT.glob("*.css"))
SCRIPTS = sorted(p for p in ROOT.glob("*.js"))
errors, checks = [], 0


def check(ok, message):
    global checks
    checks += 1
    if not ok:
        errors.append(message)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.styles, self.scripts, self._grab = [], [], [], None

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        for key in ("src", "href", "xlink:href"):
            value = props.get(key)
            if value and tag in ("img", "script", "link", "image", "source"):
                self.refs.append(value)
        if props.get("style"):
            self.styles.append("x{%s}" % props["style"])
        if tag == "style" or (tag == "script" and "src" not in props):
            self._grab = tag
            (self.styles if tag == "style" else self.scripts).append("")

    def handle_data(self, data):
        if self._grab:
            (self.styles if self._grab == "style" else self.scripts)[-1] += data

    def handle_endtag(self, tag):
        if tag == self._grab:
            self._grab = None


def local(ref):
    ref = ref.split("#")[0].split("?")[0]
    return None if not ref or ref.startswith(("http:", "https:", "data:", "mailto:")) else ref


parsed = {}
for page in PAGES:
    parser = Page()
    parser.feed(page.read_text(encoding="utf-8"))
    parsed[page.name] = parser
    for ref in parser.refs:
        if local(ref):
            check((ROOT / local(ref)).is_file(), "%s: manca %s" % (page.name, ref))

# Every literal asset path written in a script or stylesheet must exist.
for source in STYLES + SCRIPTS + PAGES:
    text = source.read_text(encoding="utf-8")
    for ref in set(re.findall(r"""['"(](assets/[A-Za-z0-9_./-]+\.(?:png|webp|svg|wav|mp3))""", text)):
        check((ROOT / ref).is_file(), "%s: manca %s" % (source.name, ref))

# Names composed while playing ('assets/habitat/'+name+'.webp') escape the literal search above.
index_text = (ROOT / "index.html").read_text(encoding="utf-8")
lexicon_text = (ROOT / "diego-lessico-carta-v1.js").read_text(encoding="utf-8")
composed = [("assets/habitat/%s.webp", re.findall(r"file:'([a-z]+)',env:", index_text) + ["mare", "terra", "cielo"]),
            ("assets/diegoland/carta-v1/colori/%s.png", re.findall(r"file:'([a-z]+)',answer:", index_text)),
            ("assets/diegoland/menu-canonico-v2/%s.png", re.findall(r'"file":"([a-z0-9-]+)"', (ROOT / "diego-bestiario.js").read_text())),
            ("assets/parole/%s.mp3", [w.lower() for w in re.findall(r"word:'([A-Z]+)'", lexicon_text)])]
for pattern, names in composed:
    check(len(names) >= 10, "elenco dei nomi non trovato per " + pattern)
    for name in names:
        check((ROOT / (pattern % name)).is_file(), "risorsa composta mancante: " + pattern % name)

# No two copies of the same code, and no code nobody loads.
by_hash = {}
for source in STYLES + SCRIPTS:
    by_hash.setdefault(hashlib.sha256(source.read_bytes()).hexdigest(), []).append(source.name)
for names in by_hash.values():
    check(len(names) == 1, "copie identiche: " + " = ".join(names))
loaded = " ".join(" ".join(p.refs) for p in parsed.values()) + " ".join(s.read_text() for s in STYLES)
for source in STYLES + SCRIPTS:
    if source.name not in ("sw.js", "diego-runtime.js", "diego-audio.js"):
        check(source.name in loaded, "file non caricato da nessuna pagina: " + source.name)

# New documents must bypass a legacy service worker that cached the old runtime URL.
for name, parser in parsed.items():
    check("diego-runtime.js" not in parser.refs, name + ": usa il runtime precedente in cache")
    check("diego-audio.js" not in parser.refs, name + ": usa il modulo audio precedente in cache")

# --- CSS that Chromium 63 silently drops ------------------------------------------------
MODERN = re.compile(r"\b(?:clamp|min|max)\(|\d(?:dvh|svh|lvh)\b|\benv\(")


def rules(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for body in re.findall(r"\{([^{}]*)\}", css):
        yield [(d.split(":", 1)[0].strip().lower(), d.split(":", 1)[1].strip()) for d in body.split(";") if ":" in d]


def lint_css(origin, css):
    for declarations in rules(css):
        seen = set()
        for prop, value in declarations:
            if prop == "inset":
                check(False, "%s: 'inset' non esiste su Tizen (usare top/left/right/bottom)" % origin)
            elif prop == "aspect-ratio":
                pass  # decorative on modern engines: the games size their boards explicitly
            elif MODERN.search(value) and not prop.startswith("--"):
                # flex `gap` is covered by margins (parity test); grid `gap` by `grid-gap`
                check(prop in seen or (prop == "gap" and "grid-gap" in seen), "%s: '%s:%s' senza ripiego per Tizen" % (origin, prop, value[:50]))
            seen.add(prop)



# --- --fix: add the fallback declarations (invisible to current browsers) --------------
def split_declarations(body):
    """Split on ';' outside quotes, parentheses and comments, keeping every byte."""
    parts, start, depth, quote, i = [], 0, 0, None, 0
    while i < len(body):
        c = body[i]
        if quote:
            quote = None if c == quote and body[i - 1] != "\\" else quote
        elif body.startswith("/*", i):
            i = body.index("*/", i) + 1
        elif c in "'\"":
            quote = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        elif c == ";" and depth == 0:
            parts.append(body[start:i])
            start = i + 1
        i += 1
    parts.append(body[start:])
    return parts


def arguments(text):
    out, depth, start = [], 0, 0
    for i, c in enumerate(text):
        depth += (c == "(") - (c == ")")
        if c == "," and depth == 0:
            out.append(text[start:i].strip())
            start = i + 1
    out.append(text[start:].strip())
    return out


def plain_value(value):
    """clamp(a,b,c) -> b; min()/max() -> the argument that follows the screen size."""
    while True:
        match = re.search(r"\b(clamp|min|max)\(", value)
        if not match:
            return value
        depth, end = 1, match.end()
        while depth:
            depth += (value[end] == "(") - (value[end] == ")")
            end += 1
        args = arguments(value[match.end():end - 1])
        if match.group(1) == "clamp":
            chosen = args[1]
        else:
            chosen = next((a for a in args if re.search(r"\d(vw|vh)\b|calc", a)), next((a for a in args if "%" in a), args[0]))
        if re.search(r"[+*/]|\s-\s", chosen) and not chosen.startswith("calc("):
            chosen = "calc(%s)" % chosen
        value = value[:match.start()] + chosen + value[end:]


def fix_block(body):
    seen, out = set(), []
    for part in split_declarations(body):
        code = re.sub(r"/\*.*?\*/", "", part, flags=re.S)
        if ":" not in code:
            out.append(part)
            continue
        prop, value = code.split(":", 1)
        prop, value = prop.strip().lower(), value.strip()
        lead = part[:len(part) - len(part.lstrip())]
        if prop == "inset":
            v = value.replace("!important", "").split()
            v = [v[0]] * 4 if len(v) == 1 else v * 2 if len(v) == 2 else v + [v[1]] if len(v) == 3 else v
            flag = "!important" if "!important" in value else ""
            out.append(lead + ";".join("%s:%s%s" % (k, x, flag) for k, x in zip(("top", "right", "bottom", "left"), v)))
            seen.update(("top", "right", "bottom", "left"))
            continue
        if prop == "gap" and "grid-gap" not in seen:
            out.append(lead + "grid-gap:" + plain_value(value))
            seen.add("grid-gap")
        if prop not in ("gap", "aspect-ratio") and not prop.startswith("--") and MODERN.search(value) and prop not in seen:
            fallback = plain_value(value)
            if not MODERN.search(fallback):
                out.append(lead + prop + ":" + fallback)
        seen.add(prop)
        out.append(part)
    return ";".join(out)


def fix_css(css):
    return re.sub(r"\{([^{}]*)\}", lambda m: "{" + fix_block(m.group(1)) + "}", css)


if "--fix" in sys.argv:
    changed = []
    for source in STYLES + PAGES:
        text = source.read_text(encoding="utf-8")
        if source.suffix == ".css":
            new = fix_css(text)
        else:
            new = re.sub(r"(<style[^>]*>)(.*?)(</style>)", lambda m: m.group(1) + fix_css(m.group(2)) + m.group(3), text, flags=re.S)
        if new != text:
            source.write_text(new, encoding="utf-8")
            changed.append(source.name)
    print("ripieghi aggiunti in:", ", ".join(changed) or "nessun file")

for source in STYLES:
    lint_css(source.name, source.read_text(encoding="utf-8"))
for name, parser in parsed.items():
    if "--fix" in sys.argv:
        parser = Page()
        parser.feed((ROOT / name).read_text(encoding="utf-8"))
    for block in parser.styles:
        lint_css(name, block)
for source in SCRIPTS:
    for text in re.findall(r"""cssText\s*=\s*['"]([^'"]+)""", source.read_text()):
        lint_css(source.name, "x{%s}" % text)

# --- JavaScript: compiled by the real Tizen engine ---------------------------------------
if engine_binary("flip")[0]:
    browser = Browser("flip", 800, 600)
    try:
        programs = [(s.name, s.read_text()) for s in SCRIPTS] + [(n, code) for n, p in parsed.items() for code in p.scripts]
        for origin, code in programs:
            worker = origin == "sw.js"
            problem = browser.js("(function(){try{new Function(%s);return ''}catch(e){return String(e)}})()" % json.dumps(code))
            check(not problem, "%s: il motore Tizen non compila: %s" % (origin, problem))
    finally:
        browser.close()
else:
    print("NOTA: motore Chromium 63 assente, sintassi Tizen non verificata")

release = subprocess.run([sys.executable, str(ROOT / "scripts" / "rilascia.py"), "--check"], capture_output=True, text=True)
check(release.returncode == 0, "versione non aggiornata (eseguire scripts/rilascia.py): " + release.stdout.strip())

print("STATICO: %d controlli, %d problemi" % (checks, len(errors)))
for message in errors:
    print("  -", message)
sys.exit(1 if errors else 0)
