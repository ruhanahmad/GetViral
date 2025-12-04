import json
import urllib.parse
import urllib.request
import socket
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


def fetch_text(url, timeout=6):
    req = urllib.request.Request(url, headers={"User-Agent": "viral-launcher/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace").strip()


def shorten_isgd(target):
    u = "https://is.gd/create.php?format=simple&url=" + urllib.parse.quote(target, safe="")
    try:
        s = fetch_text(u)
        if s.startswith("http"):
            return s, "is.gd"
    except Exception:
        pass
    return None, None


def shorten_vgd(target):
    u = "https://v.gd/create.php?format=simple&url=" + urllib.parse.quote(target, safe="")
    try:
        s = fetch_text(u)
        if s.startswith("http"):
            return s, "v.gd"
    except Exception:
        pass
    return None, None


def shorten_cleanuri(target):
    api = "https://cleanuri.com/api/v1/shorten"
    data = urllib.parse.urlencode({"url": target}).encode("utf-8")
    try:
        req = urllib.request.Request(api, data=data, headers={"User-Agent": "viral-launcher/1.0", "Content-Type": "application/x-www-form-urlencoded"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        obj = json.loads(raw)
        s = obj.get("result_url")
        if s and s.startswith("http"):
            return s, "cleanuri"
    except Exception:
        pass
    return None, None


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/shorten"):
            self.handle_shorten()
        else:
            super().do_GET()

    def handle_shorten(self):
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        url = (qs.get("url") or [""])[0]
        ok = False
        short = None
        provider = None
        if url:
            short, provider = shorten_isgd(url)
            if not short:
                short, provider = shorten_vgd(url)
            if not short:
                short, provider = shorten_cleanuri(url)
            ok = bool(short)

        body = json.dumps({"ok": ok, "short": short or url, "provider": provider}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)


def main():
    addr = ("", 8000)
    with ThreadingHTTPServer(addr, Handler) as httpd:
        try:
            print(f"Serving on http://localhost:{addr[1]}/")
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            httpd.server_close()


if __name__ == "__main__":
    # Make DNS timeouts shorter for snappy failures
    socket.setdefaulttimeout(7)
    main()