# Copyright (c) 2026 GitOps Manager, S.L.
# SPDX-License-Identifier: Apache-2.0
"""The example app: one page and one picture, served on port 8000.

It uses only the Python standard library, so the image needs nothing but
python3. GET /healthz answers "ok" for the Kubernetes probes.
"""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8000"))
HERE = os.path.dirname(os.path.abspath(__file__))

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>GitOps Manager</title>
  <style>
    html, body {
      margin: 0;
      padding: 0;
      height: 100%;
      background: black;
      color: white;
      font-family: sans-serif;
      overflow: hidden;
    }

    .hero-container {
      position: relative;
      width: 100%;
      height: 100%;
      display: flex;
      justify-content: center;
      align-items: center;
    }

    .hero-image {
      position: absolute;
      width: 100%;
      height: 100%;
      object-fit: cover;
      opacity: 0;
      transform: translateY(20px);
      transition: opacity 2s ease-out, transform 2s ease-out;
    }

    .hero-image.loaded {
      opacity: 1;
      transform: translateY(0);
    }

    .hero-caption {
      position: relative;
      z-index: 2;
      font-size: 2.5rem;
      padding: 1rem 2rem;
      background-color: rgba(0, 0, 0, 0.5);
      border-radius: 12px;
      opacity: 0;
      transition: opacity 1.5s ease-in 1.5s;
    }

    .hero-caption.visible {
      opacity: 1;
    }
  </style>
</head>
<body>
  <div class="hero-container">
    <img src="/bg.jpg" class="hero-image" id="bg" alt="">
    <div class="hero-caption" id="caption">
      Get there faster with <strong>GitOps Manager<sup>&trade;</sup></strong>!
    </div>
  </div>
  <script>
    const bg = document.getElementById('bg');
    const caption = document.getElementById('caption');
    const show = () => {
      bg.classList.add('loaded');
      caption.classList.add('visible');
    };
    if (bg.complete) { show(); } else { bg.onload = show; bg.onerror = show; }
  </script>
</body>
</html>
""".encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            self.reply(200, "text/html; charset=utf-8", PAGE)
        elif path == "/bg.jpg":
            try:
                with open(os.path.join(HERE, "bg.jpg"), "rb") as f:
                    self.reply(200, "image/jpeg", f.read())
            except FileNotFoundError:
                self.send_error(404, "Image not found")
        elif path == "/healthz":
            self.reply(200, "text/plain; charset=utf-8", b"ok\n")
        else:
            self.send_error(404, "Not Found")

    do_HEAD = do_GET

    def log_message(self, format, *args):
        # The probes call /healthz every few seconds; keep them out of the log.
        if self.path != "/healthz":
            super().log_message(format, *args)


if __name__ == "__main__":
    print(f"Starting python-hello on port {PORT}", flush=True)
    ThreadingHTTPServer(("", PORT), Handler).serve_forever()
