"""Every screen of Diego the lab must cover, and how to reach it."""

# id, page (with query), javascript to reach the state, selector of the play surface
SCREENS = [
    ("menu", "index.html", None),
    ("topic-pregrafismo", "index.html?topic=pregrafismo", None),
    ("topic-matematica", "index.html?topic=matematica", None),
    ("topic-animali", "index.html?topic=animali", None),
    ("abbina", "index.html?game=match", None),
    ("uguale", "index.html?game=same", None),
    ("memoria", "index.html?game=memory", None),
    ("pesca", "pesca.html", None),
    ("animali-1", "index.html?game=habitat1", None),
    ("animali-2", "index.html?game=habitat2", None),
    ("colori", "index.html?game=colori", None),
    ("conta", "conta-flip-v4.html", None),
    ("segni", "pregrafismo.html", None),
    ("segni-percorsi", "pregrafismo.html", "document.getElementById('teacherChapters').click()"),
    ("segni-docente", "pregrafismo.html", "document.getElementById('toolToggle').click()"),
    ("lettere", "pregrafismo.html?raccolta=scrivi", None),
    ("diego-nome", "pregrafismo.html?raccolta=diego", None),
    ("parole", "parole.html", None),
    ("parole-serie2", "parole.html?serie=2", None),
    ("scacchi", "scacchi-stelle.html", None),
    ("bolle", "trova-il-numero.html", None),
    ("bolle-capitoli", "trova-il-numero.html", "document.getElementById('chapters').click()"),
    ("unisci", "unisci-quantita.html", None),
    ("acqua-splash", "acqua.html", None),
    ("acqua-piscina", "acqua.html?game=pool", None),
    ("colori-storico", "colori-animali.html", None),
    ("test-lim", "test-lim.html", None),
    ("diagnostica", "diagnostica-flip.html", None),
    ("offline", "offline-check.html", None),
    ("prova-suoni", "prova-suoni.html", None),
    ("crediti", "crediti-foto.html", None),
]

# name: width, height (CSS pixels). "lim" rows get the stricter finger-size rules.
VIEWPORTS = {
    "lim-1080": (1920, 1080),
    "lim-4k": (3840, 2160),
    "flip-dpr2": (960, 540),
    "desktop": (1366, 768),
    "tablet": (1024, 768),
    "tablet-vert": (768, 1024),
    "telefono-vert": (393, 873),
    "telefono-piccolo": (360, 800),
    "telefono-orizz": (873, 393),
}
