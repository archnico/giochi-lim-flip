"""Local static server for the lab: the site exactly as GitHub Pages serves it."""
import email.utils, functools, gzip, http.server, os, threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


TEXT = (".html", ".css", ".js", ".json", ".webmanifest", ".svg")


class Handler(http.server.SimpleHTTPRequestHandler):
    delay = 0.0
    max_age = 600  # same policy as GitHub Pages
    requests = []
    compressed = 0
    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map,
                          **{".js": "application/javascript", ".webmanifest": "application/manifest+json", ".webp": "image/webp"})

    def log_message(self, *args):
        pass

    def do_GET(self):
        type(self).requests.append(self.path)
        if type(self).delay:
            time.sleep(type(self).delay)
        if not self.send_compressed():
            super().do_GET()

    def send_compressed(self):
        """Text files go out gzipped, with 304 revalidation, as GitHub Pages does."""
        path = self.translate_path(self.path)
        if os.path.isdir(path):
            path = os.path.join(path, "index.html")
        if "gzip" not in self.headers.get("Accept-Encoding", "") or not path.endswith(TEXT) or not os.path.isfile(path):
            return False
        modified = int(os.path.getmtime(path))
        since = email.utils.parsedate_tz(self.headers.get("If-Modified-Since", ""))
        if since and email.utils.mktime_tz(since) >= modified:
            self.send_response(304)
            self.end_headers()
            return True
        with open(path, "rb") as handle:
            body = gzip.compress(handle.read(), 6)
        type(self).compressed += 1
        self.send_response(200)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Vary", "Accept-Encoding")
        self.send_header("Last-Modified", self.date_time_string(modified))
        self.end_headers()
        self.wfile.write(body)
        return True

    def end_headers(self):
        self.send_header("Cache-Control", "max-age=%d" % type(self).max_age)
        super().end_headers()


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass  # the browser aborts connections while navigating: not a finding


def serve(root=ROOT):
    handler = type("LabHandler", (Handler,), {"requests": [], "delay": 0.0, "max_age": 600, "compressed": 0})
    server = Server(("127.0.0.1", 0), functools.partial(handler, directory=str(root)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, handler, "http://127.0.0.1:%d/" % server.server_address[1]
