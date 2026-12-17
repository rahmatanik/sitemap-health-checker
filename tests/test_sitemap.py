import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sitemap_health import parse_sitemap, collect_urls, check_all  # noqa: E402

INDEX = b"""<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <sitemap><loc>{base}/post-sitemap.xml</loc></sitemap>
</sitemapindex>"""
POSTS = b"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{base}/ok</loc></url><url><loc>{base}/moved</loc></url>
  <url><loc>{base}/gone</loc></url><url><loc>{base}/nohead</loc></url>
</urlset>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _route(self, head):
        base = f"http://127.0.0.1:{self.server.server_port}".encode()
        if self.path == "/sitemap_index.xml":
            body = INDEX.replace(b"{base}", base)
        elif self.path == "/post-sitemap.xml":
            body = POSTS.replace(b"{base}", base)
        elif self.path == "/ok":
            body = b"hello"
        elif self.path == "/moved":
            self.send_response(301); self.send_header("Location", "/ok"); self.end_headers(); return
        elif self.path == "/nohead" and head:
            self.send_response(405); self.end_headers(); return
        elif self.path == "/nohead":
            body = b"get only"
        else:
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers()
        if not head:
            self.wfile.write(body)

    def do_GET(self):
        self._route(False)

    def do_HEAD(self):
        self._route(True)


class SitemapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def test_parse(self):
        pages, children = parse_sitemap(INDEX)
        self.assertEqual((pages, children), ([], ["{base}/post-sitemap.xml"]))

    def test_end_to_end(self):
        urls = collect_urls(self.base + "/sitemap_index.xml")
        self.assertEqual(len(urls), 4)
        res = {r.url.rsplit("/", 1)[1]: r for r in check_all(urls, workers=4)}
        self.assertEqual(res["ok"].category, "ok")
        self.assertEqual((res["moved"].category, res["moved"].location), ("redirect", "/ok"))
        self.assertEqual(res["gone"].status, 404)
        self.assertEqual(res["nohead"].status, 200)


if __name__ == "__main__":
    unittest.main()
