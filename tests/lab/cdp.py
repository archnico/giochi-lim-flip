"""Minimal Chrome DevTools Protocol driver (stdlib only) for the Diego lab.

The same code drives a current Chromium and the Chromium 63 engine used by
Samsung Tizen 5, so both are measured in exactly the same way.
"""
import base64, json, os, re, shutil, socket, struct, subprocess, tempfile, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD_ENGINE_DIR = Path(os.environ.get("DIEGO_CHROMIUM63", ROOT / ".lab" / "chromium63"))


def engine_binary(engine):
    if engine == "flip":
        binary = OLD_ENGINE_DIR / "chrome-linux" / "chrome"
        return (str(binary) if binary.is_file() else None), {"LD_LIBRARY_PATH": str(OLD_ENGINE_DIR / "stub")}
    return os.environ.get("DIEGO_CHROMIUM") or shutil.which("chromium") or shutil.which("google-chrome"), {}


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class WebSocket:
    """Just enough RFC 6455 for a local DevTools endpoint."""

    def __init__(self, url, timeout=30):
        host, rest = url[len("ws://"):].split(":", 1)
        port, path = rest.split("/", 1)
        self.sock = socket.create_connection((host, int(port)), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall(("GET /%s HTTP/1.1\r\nHost: %s:%s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                           "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (path, host, port, key)).encode())
        self.buffer = b""
        while b"\r\n\r\n" not in self.buffer:
            self.buffer += self._more()
        head, self.buffer = self.buffer.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise RuntimeError("websocket refused: %r" % head[:200])

    def _more(self):
        chunk = self.sock.recv(1 << 16)
        if not chunk:
            raise RuntimeError("websocket closed")
        return chunk

    def _take(self, count):
        while len(self.buffer) < count:
            self.buffer += self._more()
        data, self.buffer = self.buffer[:count], self.buffer[count:]
        return data

    def send(self, text, opcode=1):
        data = text.encode() if isinstance(text, str) else text
        head = bytearray([0x80 | opcode])
        if len(data) < 126:
            head.append(0x80 | len(data))
        elif len(data) < 1 << 16:
            head.append(0x80 | 126)
            head += struct.pack(">H", len(data))
        else:
            head.append(0x80 | 127)
            head += struct.pack(">Q", len(data))
        mask = os.urandom(4)
        head += mask
        repeated = (mask * (len(data) // 4 + 1))[:len(data)]
        masked = (int.from_bytes(data, "big") ^ int.from_bytes(repeated, "big")).to_bytes(len(data), "big") if data else b""
        self.sock.sendall(bytes(head) + masked)

    def recv(self):
        message = b""
        while True:
            first, second = self._take(2)
            length = second & 0x7F
            if length == 126:
                length = struct.unpack(">H", self._take(2))[0]
            elif length == 127:
                length = struct.unpack(">Q", self._take(8))[0]
            payload = self._take(length)
            opcode = first & 0x0F
            if opcode == 9:
                self.send(payload, 10)
                continue
            if opcode == 8:
                raise RuntimeError("websocket closed by browser")
            message += payload
            if first & 0x80:
                return message.decode("utf-8", "replace")


class Browser:
    def __new__(cls, engine="modern", width=1920, height=1080, profile=None):
        if cls is Browser and engine == "modern":
            return super().__new__(ModernBrowser)
        return super().__new__(cls)

    def __init__(self, engine="modern", width=1920, height=1080, profile=None):
        binary, extra_env = engine_binary(engine)
        if not binary:
            raise FileNotFoundError("engine %r not available" % engine)
        self.engine, self.ids, self.events, self.errors = engine, 0, [], []
        self.own_profile = profile is None
        self.profile = str(profile) if profile else tempfile.mkdtemp(prefix="diego-lab-")
        port = free_port()
        self.process = subprocess.Popen(
            [binary, "--headless", "--no-proxy-server", "--disable-background-networking", "--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage", "--mute-audio",
             "--no-first-run", "--disable-extensions", "--enable-precise-memory-info", "--autoplay-policy=no-user-gesture-required",
             "--remote-debugging-port=%d" % port, "--user-data-dir=" + self.profile,
             "--window-size=%d,%d" % (width, height), "about:blank"],
            env=dict(os.environ, **extra_env), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        target = None
        for _ in range(150):
            try:
                with urllib.request.urlopen("http://127.0.0.1:%d/json" % port, timeout=2) as response:
                    pages = [t for t in json.load(response) if t.get("type") == "page"]
                if pages:
                    target = pages[0]["webSocketDebuggerUrl"]
                    break
            except Exception:
                pass
            time.sleep(0.1)
        if not target:
            self.close()
            raise RuntimeError("browser did not expose DevTools")
        self.ws = WebSocket(target)
        for domain in ("Page", "Runtime", "Log", "Network"):
            self.call(domain + ".enable")
        self.viewport(width, height)

    # -- protocol -----------------------------------------------------------
    def _handle(self, message):
        method, params = message.get("method"), message.get("params", {})
        if method == "Log.entryAdded" and params.get("entry", {}).get("url", "").endswith("/favicon.ico"):
            return  # Chrome requests this automatically on pages without an icon.
        if method == "Runtime.exceptionThrown":
            detail = params.get("exceptionDetails", {})
            text = detail.get("exception", {}).get("description") or detail.get("text")
            self.errors.append("exception: %s @ %s:%s" % (str(text).split("\n")[0], detail.get("url", "").split("/")[-1], detail.get("lineNumber")))
        elif method == "Log.entryAdded" and params.get("entry", {}).get("level") == "error":
            entry = params["entry"]
            self.errors.append("log: %s %s" % (entry.get("text"), entry.get("url", "").split("/")[-1]))
        elif method == "Runtime.consoleAPICalled" and params.get("type") == "error":
            self.errors.append("console: " + " ".join(str(a.get("value", a.get("description"))) for a in params.get("args", [])))
        self.events.append(message)
        del self.events[:-400]

    def call(self, method, **params):
        self.ids += 1
        wanted = self.ids
        self.ws.send(json.dumps({"id": wanted, "method": method, "params": params}))
        while True:
            message = json.loads(self.ws.recv())
            if message.get("id") == wanted:
                if "error" in message:
                    raise RuntimeError("%s: %s" % (method, message["error"].get("message")))
                return message.get("result", {})
            self._handle(message)

    # -- page helpers --------------------------------------------------------
    def viewport(self, width, height, scale=1, touch=True):
        self.size = (width, height)
        self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=scale, mobile=False)
        try:
            self.call("Emulation.setTouchEmulationEnabled", enabled=touch, maxTouchPoints=10 if touch else 1)
        except RuntimeError:
            pass

    def on_new_document(self, source):
        """Script that runs before any page script (used to seed Math.random)."""
        try:
            self.call("Page.addScriptToEvaluateOnNewDocument", source=source)
        except RuntimeError:
            self.call("Page.addScriptToEvaluateOnLoad", scriptSource=source)

    def js(self, expression, wait=True):
        result = self.call("Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=wait)
        if "exceptionDetails" in result:
            detail = result["exceptionDetails"]
            raise RuntimeError("js: %s" % (detail.get("exception", {}).get("description") or detail.get("text")))
        return result.get("result", {}).get("value")

    def settle(self, ms=120):
        self.js("new Promise(function(done){requestAnimationFrame(function(){requestAnimationFrame(function(){setTimeout(done,%d)})})})" % ms)

    def go(self, url, ms=200):
        self.events = []
        self.call("Page.navigate", url=url)
        deadline = time.time() + 30
        while time.time() < deadline:
            if any(e.get("method") == "Page.loadEventFired" for e in self.events):
                break
            self.js("1", wait=False)
            time.sleep(0.03)
        self.wait("document.readyState==='complete'&&Array.prototype.every.call(document.images,function(i){return i.complete})", 15)
        self.settle(ms)

    def wait(self, expression, timeout=8):
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                if self.js("Promise.resolve(%s).then(Boolean)" % expression):
                    return True
            except RuntimeError:
                pass
            time.sleep(0.05)
        return False

    def touch(self, kind, x=0, y=0):
        points = [] if kind in ("touchEnd", "touchCancel") else [{"x": x, "y": y, "id": 1, "state": "touchPressed" if kind == "touchStart" else "touchMoved"}]
        self.call("Input.dispatchTouchEvent", type=kind, touchPoints=points)

    def tap(self, x, y):
        self.touch("touchStart", x, y)
        self.touch("touchEnd")

    def tap_element(self, expression):
        """Real finger tap on the centre of the element returned by a JS expression."""
        point = self.js("(function(){var e=(%s);if(!e)return null;var r=e.getBoundingClientRect();"
                        "return [r.left+r.width/2,r.top+r.height/2]})()" % expression)
        if not point:
            raise RuntimeError("tap: no element for " + expression)
        self.tap(*point)

    def screenshot(self, path):
        data = self.call("Page.captureScreenshot", format="png")["data"]
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(base64.b64decode(data))

    def close(self):
        try:
            self.process.terminate()
            self.process.wait(timeout=8)
        except Exception:
            self.process.kill()
        if self.own_profile:
            shutil.rmtree(self.profile, ignore_errors=True)


class ModernBrowser(Browser):
    """Use Playwright's browser transport for recent Chromium on localhost."""

    def __init__(self, engine="modern", width=1920, height=1080, profile=None):
        from playwright.sync_api import Error, sync_playwright
        self.engine, self.events, self.errors = engine, [], []
        self.error_type = Error
        self.playwright = sync_playwright().start()
        try:
            launch = {"executable_path": engine_binary(engine)[0],
                      "args": ["--disable-dev-shm-usage", "--mute-audio", "--enable-precise-memory-info",
                               "--autoplay-policy=no-user-gesture-required"]}
            context = {"viewport": {"width": width, "height": height}, "has_touch": True}
            self.browser = None
            if profile:
                self.context = self.playwright.chromium.launch_persistent_context(str(profile), **launch, **context)
            else:
                self.browser = self.playwright.chromium.launch(**launch)
                self.context = self.browser.new_context(**context)
            self.page = self.context.pages[0] if self.context.pages else self.context.new_page()
            self.session = self.context.new_cdp_session(self.page)
            for domain, events in {"Runtime": ("exceptionThrown", "consoleAPICalled"), "Log": ("entryAdded",)}.items():
                for event in events:
                    name = domain + "." + event
                    self.session.on(name, lambda params, name=name: self._handle({"method": name, "params": params}))
                self.call(domain + ".enable")
            self.viewport(width, height)
        except Exception:
            self.playwright.stop()
            raise

    def call(self, method, **params):
        try:
            return self.session.send(method, params)
        except self.error_type as error:
            raise RuntimeError(str(error)) from error

    def on_new_document(self, source):
        try:
            self.call("Page.addScriptToEvaluateOnNewDocument", source=source)
        except RuntimeError:
            self.context.add_init_script(script=source)

    def go(self, url, ms=200):
        self.events = []
        self.page.goto(url, wait_until="load", timeout=30000)
        self.wait("Array.prototype.every.call(document.images,function(i){return i.complete})", 10)
        self.settle(ms)

    def close(self):
        try:
            if self.browser:
                self.browser.close()
            else:
                self.context.close()
        finally:
            self.playwright.stop()
