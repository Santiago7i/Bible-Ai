"""Búsqueda bíblica RV1865 sin invocar a DeepSeek."""

import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

from services.bible_service import preparar_pregunta, versiones_disponibles


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        if parsed.path == "/api/versions":
            return self.respond(200, versiones_disponibles())
        if parsed.path != "/api/search":
            return self.respond(404, {"error": "No encontrado"})
        query = params.get("q", [""])[0].strip()
        version = params.get("version", ["rv1865"])[0]
        if not query or len(query) > 200:
            return self.respond(400, {"error": "Escribe una búsqueda de hasta 200 caracteres."})
        try:
            result = preparar_pregunta(query, version)
            result.pop("context_evidence", None)
            return self.respond(200, {**result, "query": query, "verses": result["evidence"]})
        except ValueError as error:
            return self.respond(400, {"error": str(error)})
        except OSError as error:
            return self.respond(500, {"error": str(error)})

    def do_POST(self):
        return self.respond(405, {"error": "Usa GET para buscar pasajes."})

    def respond(self, status, payload):
        content = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "public, max-age=60")
        self.end_headers()
        self.wfile.write(content)
