"""Vercel Function: explicación breve apoyada en pasajes recuperados."""

import json
from http.server import BaseHTTPRequestHandler

from services.agent_service import (
    AgentNotConfiguredError,
    AgentProviderError,
    responder_pregunta,
)


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 8_000:
                return self.respond(413, {"error": "La petición debe ser menor de 8 KB."})
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            question = body.get("question") if isinstance(body, dict) else None
            version = body.get("version") if isinstance(body, dict) else None
            if not isinstance(question, str) or not question.strip() or len(question) > 500:
                return self.respond(400, {"error": "Escribe una pregunta de hasta 500 caracteres."})
            result = responder_pregunta(question.strip(), version)
            return self.respond(200, result)
        except AgentNotConfiguredError:
            return self.respond(503, {"error": "El asistente de IA aún no está configurado en el servidor."})
        except AgentProviderError as error:
            return self.respond(502, {"error": str(error)})
        except (ValueError, json.JSONDecodeError):
            return self.respond(400, {"error": "La petición no tiene un formato válido."})
        except Exception as error:
            print(f"Error no controlado en /api/ask: {type(error).__name__}")
            return self.respond(500, {"error": "La función de IA tuvo un error interno. Revisa los registros de api/ask en Vercel."})

    def do_GET(self):
        return self.respond(405, {"error": "Usa POST para enviar una pregunta."})

    def respond(self, status, payload):
        content = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)
