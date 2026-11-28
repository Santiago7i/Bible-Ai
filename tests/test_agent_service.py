import json
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError
from io import BytesIO

from services.agent_service import (
    AgentProviderError,
    AgentNotConfiguredError,
    construir_payload,
    generar_explicacion,
    responder_pregunta,
)


class AgentTests(unittest.TestCase):
    def test_prompt_contains_only_retrieved_evidence(self):
        evidence = [{"book": "Santiago", "chapter": 1, "verse": 5, "text": "Texto de prueba."}]
        payload = construir_payload("¿Qué dice sobre sabiduría?", evidence, "test-model")
        self.assertIn("Santiago 1:5", payload["input"])
        self.assertIn("Texto de prueba", payload["input"])
        self.assertIn("No inventes citas", payload["instructions"])
        self.assertIn("No respondas solo sí o no", payload["instructions"])
        self.assertIn("frase de búsqueda", payload["instructions"])
        self.assertIn("no identifican al autor", payload["instructions"])
        self.assertIn("voz pastoral cristiana cercana", payload["instructions"])
        self.assertIn("responde con humanidad y tranquilidad", payload["instructions"])
        self.assertIn("no repitas el resumen anterior", payload["instructions"])
        self.assertIn("paso pequeño, concreto y realista", payload["instructions"])
        self.assertEqual(payload["reasoning"], {"effort": "none"})
        self.assertEqual(payload["max_output_tokens"], 600)

    def test_payload_carries_chat_history_but_keeps_passages_as_evidence(self):
        evidence = [{"book": "Santiago", "chapter": 1, "verse": 5, "text": "Texto bíblico."}]
        history = [
            {"role": "user", "content": "¿Qué significa pedir sabiduría?"},
            {"role": "assistant", "content": "Una respuesta previa."},
        ]
        payload = construir_payload(
            "¿Y cómo se aplica?", evidence, "test-model", history, "falta de sabiduría"
        )
        self.assertIn("Santiago 1:5", payload["input"])
        self.assertIn("Búsqueda inicial: falta de sabiduría", payload["input"])
        self.assertIn("Persona: ¿Qué significa pedir sabiduría?", payload["input"])
        self.assertIn("Biblia IA: Una respuesta previa.", payload["input"])
        self.assertIn("Pregunta actual: ¿Y cómo se aplica?", payload["input"])
        self.assertIn("no es evidencia bíblica", payload["instructions"])

    def test_agent_requires_server_side_api_key(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(AgentNotConfiguredError):
                generar_explicacion("Pregunta", [{"book": "Santiago", "chapter": 1, "verse": 5, "text": "Texto"}])

    def test_response_text_is_extracted_from_responses_api_shape(self):
        response_payload = {"output": [{"type": "message", "content": [{"type": "output_text", "text": "Respuesta basada en el pasaje."}]}]}
        fake_response = MagicMock()
        fake_response.__enter__.return_value.read.return_value = json.dumps(response_payload).encode("utf-8")
        with patch.dict("os.environ", {"DEEPSEEK_API_KEY": "test-key", "DEEPSEEK_MODEL": "test-model"}):
            with patch("services.agent_service.urlopen", return_value=fake_response) as request:
                result = generar_explicacion("¿Qué dice Santiago?", [{"book": "Santiago", "chapter": 1, "verse": 5, "text": "Texto"}])
        self.assertEqual(result, "Respuesta basada en el pasaje.")
        self.assertEqual(request.call_count, 1)
        self.assertEqual(request.call_args.args[0].full_url, "https://api.deepseek.com/responses")
        self.assertEqual(request.call_args.args[0].headers["Authorization"], "Bearer test-key")
        self.assertNotIn("test-key", request.call_args.args[0].data.decode("utf-8"))

    def test_empty_or_unexpected_provider_output_returns_clear_provider_error(self):
        empty_response = {
            "status": "incomplete", "output": [], "error": None,
            "incomplete_details": {"reason": "max_output_tokens"},
        }
        fake_response = MagicMock()
        fake_response.__enter__.return_value.read.return_value = json.dumps(empty_response).encode("utf-8")
        with patch.dict("os.environ", {"DEEPSEEK_API_KEY": "test-key"}):
            with patch("services.agent_service.urlopen", return_value=fake_response):
                with self.assertRaisesRegex(AgentProviderError, "incomplete.*max_output_tokens"):
                    generar_explicacion("Pregunta", [{"book": "Santiago", "chapter": 1, "verse": 5, "text": "Texto"}])

    def test_provider_error_explains_http_rejection_without_exposing_key(self):
        error = HTTPError(
            "https://api.deepseek.com/responses", 402, "Payment Required", {},
            BytesIO(b'{"error":{"message":"Insufficient Balance"}}'),
        )
        with patch.dict("os.environ", {"DEEPSEEK_API_KEY": "secret-test-key"}):
            with patch("services.agent_service.urlopen", side_effect=error):
                with self.assertRaisesRegex(RuntimeError, "HTTP 402.*Insufficient Balance"):
                    generar_explicacion("¿Qué significa?", [{"book": "Santiago", "chapter": 1, "verse": 5, "text": "Texto"}])

    def test_invalid_provider_key_shows_only_friendly_message(self):
        body = (
            b'{"error":{"message":"Authentication Fails, Your api key: ****8636 is invalid '
            b'(request_id: private-request-id)"}}'
        )
        error = HTTPError("https://api.deepseek.com/responses", 401, "Unauthorized", {}, BytesIO(body))
        with patch.dict("os.environ", {"DEEPSEEK_API_KEY": "test-key"}):
            with patch("services.agent_service.urlopen", side_effect=error):
                with self.assertRaises(AgentProviderError) as raised:
                    generar_explicacion("Pregunta", [{"book": "Santiago", "chapter": 1, "verse": 5, "text": "Texto"}])
        self.assertIn("temporalmente desactivada", str(raised.exception))
        self.assertNotIn("8636", str(raised.exception))
        self.assertNotIn("private-request-id", str(raised.exception))

    def test_question_response_preserves_citation_and_pending_source_status(self):
        with patch("services.agent_service.generar_explicacion", return_value="Dios invita a pedir sabiduría."):
                result = responder_pregunta("Me falta sabiduría, ¿qué hago?", "rv1865")
        self.assertTrue(result["generated"])
        self.assertEqual(result["evidence"][0]["book"], "Santiago")
        self.assertTrue(any(item["verse"] == 5 for item in result["evidence"]))
        self.assertIn("pendiente", result["source_status"])

    def test_follow_up_keeps_retrieved_passages_from_initial_search(self):
        history = [{"role": "user", "content": "¿Qué dice el pasaje?"}]
        with patch("services.agent_service.generar_explicacion", return_value="Explicación de seguimiento.") as generate:
            result = responder_pregunta(
                "¿Y por qué dice que pida con fe?", "rv1865",
                "falta de sabiduría sin dudar", history,
            )
        self.assertEqual(
            [(item["book"], item["chapter"], item["verse"]) for item in result["evidence"]],
            [("Santiago", 1, 4), ("Santiago", 1, 5), ("Santiago", 1, 6)],
        )
        generate.assert_called_once_with(
            "¿Y por qué dice que pida con fe?", result["evidence"], history,
            "falta de sabiduría sin dudar",
        )


if __name__ == "__main__":
    unittest.main()
