"""Servidor local para la demo web de Biblia IA (solo biblioteca estándar)."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from services.bible_service import buscar_contexto, buscar_referencia, versiones_disponibles

ROOT = Path(__file__).resolve().parent


class BibliaHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/versions":
            return self.respond(200, versiones_disponibles())
        if path.startswith("/api/search"):
            params = parse_qs(urlparse(self.path).query)
            query = params.get("q", [""])[0]
            version = params.get("version", ["default"])[0]
            try:
                verses = buscar_referencia(query, version) or buscar_contexto(query, version)
                return self.respond(200, {"query": query, "verses": verses})
            except (ValueError, OSError) as error:
                return self.respond(400, {"error": str(error)})
        if path.startswith("/static/"):
            static_file = (ROOT / "public" / path.lstrip("/")).resolve()
            if ROOT / "public" not in static_file.parents:
                return self.respond(404, {"error": "No encontrado"})
            content_types = {".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8"}
            try:
                content = static_file.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", content_types.get(static_file.suffix, "application/octet-stream"))
                self.end_headers()
                self.wfile.write(content)
            except OSError:
                self.respond(404, {"error": "No encontrado"})
            return
        if path == "/" or path == "/index.html":
            try:
                content = (ROOT / "public" / "index.html").read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(content)
            except OSError:
                self.respond(500, {"error": "No se encontró public/index.html"})
            return
        self.respond(404, {"error": "No encontrado"})

    def respond(self, status, payload):
        content = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


if __name__ == "__main__":
    print("Biblia IA está disponible en http://localhost:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), BibliaHandler).serve_forever()
