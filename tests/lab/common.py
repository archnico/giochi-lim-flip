"""Shared plumbing for the lab: import paths, URLs per engine."""
import importlib.util, os, sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
ROOT = LAB.parents[1]
sys.path.insert(0, str(LAB))
_spec = importlib.util.spec_from_file_location("diego_site", LAB / "site.py")  # 'site' is a stdlib name
site_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(site_module)
from cdp import Browser, engine_binary  # noqa: E402
from catalog import SCREENS, VIEWPORTS  # noqa: E402

NO_WORKER = "if(navigator.serviceWorker)navigator.serviceWorker.register=function(){return new Promise(function(){})}"

AUDIT_JS = (LAB / "audit.js").read_text(encoding="utf-8")
# Same decks on every engine, so that two engines can be compared pixel by pixel.
SEED_JS = ("(function(){var s=%d;Math.random=function(){s=(s*1664525+1013904223)%%4294967296;return s/4294967296}})()")


class Target:
    """Serve the same build over localhost for both browser engines."""

    def __init__(self, engine, root=ROOT):
        self.engine, self.root = engine, Path(root).resolve()
        self.server, self.handler, self.base = site_module.serve(self.root)

    def url(self, page):
        return self.base + page

    def requested(self):
        """Paths the engine asked this server for (flip engine only)."""
        return list(self.handler.requests) if self.server else []

    def close(self):
        log = os.environ.get("DIEGO_LAB_REQUESTS")
        if log and self.server:
            with open(log, "a") as handle:
                handle.write("\n".join(self.requested()) + "\n")
        if self.server:
            self.server.shutdown()
            self.server.server_close()
