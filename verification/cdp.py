"""Minimal Chrome DevTools Protocol driver (python websockets, sync-ish via asyncio).

Usage:
    from cdp import CDP
    with CDP(width=1440, height=900) as c:
        c.goto("file:///path/file.html?selftest=1")
        print(c.eval("window.__selftest"))
        c.shot("/tmp/x.png")
        print(c.console)
"""
import asyncio, base64, json, os, shutil, socket, subprocess, tempfile, time, urllib.request

import websockets


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class CDP:
    def __init__(self, width=1440, height=900, port=None, extra=(), scale=1):
        self.width = width
        self.height = height
        self.port = port or _free_port()
        self.extra = list(extra)
        self.scale = scale
        self.console = []      # list of dicts {type, text}
        self.errors = []       # uncaught exceptions / log errors
        self._id = 0
        self._pending = {}
        self._proc = None
        self._profile = tempfile.mkdtemp(prefix="bl3d-chrome-")
        self._ws = None
        self._loop = asyncio.new_event_loop()
        self._thread = None

    # ── process ──
    def _launch(self):
        env = dict(os.environ)
        env.setdefault("TMPDIR", "/tmp")
        env["DISPLAY"] = ""
        args = [
            "chromium", "--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            "--ignore-gpu-blocklist", "--disable-gpu-sandbox",
            "--hide-scrollbars", "--mute-audio", "--no-first-run", "--disable-extensions",
            f"--remote-debugging-port={self.port}",
            f"--user-data-dir={self._profile}",
            f"--window-size={self.width},{self.height}",
            *self.extra, "about:blank",
        ]
        self._proc = subprocess.Popen(args, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json/version", timeout=1).read()
                return
            except Exception:
                time.sleep(0.1)
        raise RuntimeError("chromium did not start")

    async def _connect(self):
        data = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json").read())
        page = None
        for t in data:
            if t.get("type") == "page":
                page = t
                break
        if page is None:
            page = data[0]
        self._ws = await websockets.connect(page["webSocketDebuggerUrl"], max_size=None)
        asyncio.get_running_loop().create_task(self._reader())
        await self.send("Page.enable")
        await self.send("Runtime.enable")
        await self.send("Log.enable")
        await self._aset_viewport(self.width, self.height)

    async def _reader(self):
        try:
            async for raw in self._ws:
                msg = json.loads(raw)
                if "id" in msg:
                    fut = self._pending.pop(msg["id"], None)
                    if fut and not fut.done():
                        fut.set_result(msg)
                    continue
                m = msg.get("method")
                p = msg.get("params", {})
                if m == "Runtime.consoleAPICalled":
                    text = "".join(self._arg_text(a) for a in p.get("args", []))
                    self.console.append({"type": p.get("type"), "text": text})
                    if p.get("type") == "error":
                        self.errors.append(text)
                elif m == "Runtime.exceptionThrown":
                    d = p.get("exceptionDetails", {})
                    ex = d.get("exception", {})
                    self.errors.append(f"exception: {ex.get('description') or d.get('text')}")
                elif m == "Log.entryAdded":
                    e = p.get("entry", {})
                    if e.get("level") == "error":
                        self.errors.append(f"log: {e.get('text')} {e.get('url','')}")
        except Exception:
            pass

    @staticmethod
    def _arg_text(a):
        if "value" in a:
            v = a["value"]
            return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
        if "description" in a:
            return a["description"]
        if a.get("type") == "undefined":
            return "undefined"
        return a.get("unserializableValue", "")

    async def send(self, method, params=None):
        self._id += 1
        mid = self._id
        fut = asyncio.get_running_loop().create_future()
        self._pending[mid] = fut
        await self._ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        msg = await asyncio.wait_for(fut, timeout=120)
        if "error" in msg:
            raise RuntimeError(f"{method}: {msg['error']}")
        return msg.get("result", {})

    # ── runner ──
    def _run(self, coro):
        return self._loop.run_until_complete(coro)

    def start(self):
        self._launch()
        self._run(self._connect())
        return self

    def stop(self):
        try:
            if self._ws is not None:
                self._run(self._ws.close())
        except Exception:
            pass
        if self._proc:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=5)
            except Exception:
                self._proc.kill()
        shutil.rmtree(self._profile, ignore_errors=True)

    def __enter__(self):
        return self.start()

    def __exit__(self, *a):
        self.stop()

    # ── api ──
    def _vp_params(self, w, h, dpr, mobile, landscape):
        params = {"width": w, "height": h, "deviceScaleFactor": dpr, "mobile": mobile}
        if mobile:
            if landscape is None:
                landscape = w > h
            params["screenOrientation"] = {"type": "landscapePrimary" if landscape else "portraitPrimary",
                                           "angle": 90 if landscape else 0}
        self.width, self.height = w, h
        return params

    async def _aset_viewport(self, w, h, dpr=1, mobile=False, landscape=None):
        return await self.send("Emulation.setDeviceMetricsOverride", self._vp_params(w, h, dpr, mobile, landscape))

    def set_viewport(self, w, h, dpr=1, mobile=False, landscape=None):
        return self._run(self._aset_viewport(w, h, dpr, mobile, landscape))

    def goto(self, url, wait=1.5):
        self._run(self.send("Page.navigate", {"url": url}))
        self._run(self.send("Page.bringToFront"))
        end = time.time() + wait
        while time.time() < end:
            self._run(asyncio.sleep(0.05))
        return self

    def eval(self, expr, await_promise=True):
        r = self._run(self.send("Runtime.evaluate", {
            "expression": expr, "returnByValue": True, "awaitPromise": await_promise, "userGesture": True,
        }))
        if "exceptionDetails" in r:
            d = r["exceptionDetails"]
            raise RuntimeError("eval failed: " + json.dumps(d.get("exception", d), ensure_ascii=False)[:600])
        return r.get("result", {}).get("value")

    def wait_for(self, expr, timeout=15, interval=0.1):
        end = time.time() + timeout
        while time.time() < end:
            try:
                if self.eval(expr):
                    return True
            except Exception:
                pass
            self._run(asyncio.sleep(interval))
        return False

    def sleep(self, sec):
        self._run(asyncio.sleep(sec))

    def shot(self, path):
        r = self._run(self.send("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False}))
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "wb") as f:
            f.write(base64.b64decode(r["data"]))
        return path

    def key(self, key, code=None, text=None, vk=None):
        base = {"key": key, "code": code or key, "windowsVirtualKeyCode": vk or 0, "nativeVirtualKeyCode": vk or 0}
        self._run(self.send("Input.dispatchKeyEvent", {"type": "keyDown", **base, **({"text": text} if text else {})}))
        self._run(self.send("Input.dispatchKeyEvent", {"type": "keyUp", **base}))

    def click(self, x, y, button="left", clicks=1):
        for t in ("mousePressed", "mouseReleased"):
            self._run(self.send("Input.dispatchMouseEvent", {
                "type": t, "x": x, "y": y, "button": button, "clickCount": clicks,
            }))

    def move(self, x, y):
        self._run(self.send("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y}))

    def touch(self, x, y, kind="touchStart"):
        self._run(self.send("Input.dispatchTouchEvent", {
            "type": kind, "touchPoints": [{"x": x, "y": y}] if kind != "touchEnd" else [],
        }))

    def clear_console(self):
        self.console.clear()
        self.errors.clear()
