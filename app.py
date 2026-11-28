"""Servidor local para la demo web de Biblia IA (solo biblioteca estándar)."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from services.agent_service import AgentNotConfiguredError, AgentProviderError, responder_pregunta
from services.bible_service import preparar_pregunta, versiones_disponibles

ROOT = Path(__file__).resolve().parent


class BibliaHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/versions":
            return self.respond(200, versiones_disponibles())
        if path == "/api/search":
            params = parse_qs(urlparse(self.path).query)
            query = params.get("q", [""])[0]
            version = params.get("version", ["rv1865"])[0]
            try:
                prepared = preparar_pregunta(query, version)
                prepared.pop("context_evidence", None)
                return self.respond(200, {**prepared, "query": query, "verses": prepared["evidence"]})
            except (ValueError, OSError) as error:
                return self.respond(400, {"error": str(error)})
        if path.startswith(("/static/", "/data/")):
            static_file = (ROOT / "public" / path.lstrip("/")).resolve()
            if ROOT / "public" not in static_file.parents:
                return self.respond(404, {"error": "No encontrado"})
            content_types = {
                ".css": "text/css; charset=utf-8",
                ".js": "text/javascript; charset=utf-8",
                ".json": "application/json; charset=utf-8",
                ".md": "text/markdown; charset=utf-8",
            }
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

    def do_POST(self):
        if urlparse(self.path).path != "/api/ask":
            return self.respond(404, {"error": "No encontrado"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 8_000:
                return self.respond(413, {"error": "La petición debe ser menor de 8 KB."})
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            question = body.get("question") if isinstance(body, dict) else None
            context_question = body.get("context_question") if isinstance(body, dict) else None
            version = body.get("version") if isinstance(body, dict) else None
            history = body.get("history", []) if isinstance(body, dict) else []
            if not isinstance(question, str) or not question.strip() or len(question) > 500:
                return self.respond(400, {"error": "Escribe una pregunta de hasta 500 caracteres."})
            if not isinstance(history, list) or len(history) > 8:
                return self.respond(400, {"error": "La conversación superó el límite de turnos de esta demo."})
            safe_history = []
            for message in history:
                if (not isinstance(message, dict)
                    or message.get("role") not in {"user", "assistant"}
                    or not isinstance(message.get("content"), str)
                    or len(message["content"]) > 1_200):
                    return self.respond(400, {"error": "El historial de conversación no tiene un formato válido."})
                safe_history.append({"role": message["role"], "content": message["content"]})
            return self.respond(200, responder_pregunta(
                question.strip(), version, context_question, safe_history
            ))
        except AgentNotConfiguredError:
            return self.respond(503, {"error": "El asistente de IA aún no está configurado en el servidor."})
        except AgentProviderError as error:
            return self.respond(502, {"error": str(error)})
        except (ValueError, json.JSONDecodeError):
            return self.respond(400, {"error": "La petición no tiene un formato válido."})
        except Exception as error:
            return self.respond(500, {"error": f"Error interno de IA ({type(error).__name__})."})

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
