import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from contextlib import redirect_stdout
from io import StringIO

from app.main import main
from src.steps.assistant import KnowledgeQuery, assist, assist_text


class AssistantTests(unittest.TestCase):
    def test_bounded_text_grammar_and_abstention(self):
        result = assist_text("Welche Töne hat Hmaj7?", notation="DE")
        self.assertEqual(result.status, "OK")
        self.assertIn("Ais", result.result["written_tones"])
        self.assertEqual(assist_text("Make it interesting").status, "UNSUPPORTED_REQUEST")
        self.assertEqual(assist_text("recognize midi 128").status, "INVALID_INPUT")

    def test_existing_knowledge_boundary(self):
        known = assist(KnowledgeQuery("PROG-003-VOICE-V-I"))
        self.assertEqual(known.status, "GROUNDED")
        self.assertTrue(known.result.claims)
        absent = assist(KnowledgeQuery("synthetic unavailable instrument doctrine"))
        self.assertEqual(absent.status, "NO_EVIDENCE")
        self.assertIsNone(absent.result)

    def test_existing_entry_point_json_and_invalid_range(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "request.json"
            path.write_text(json.dumps({"kind": "keyboard", "notes": [48, 52, 55, 57]}), encoding="utf-8")
            with redirect_stdout(StringIO()) as stream:
                code = main(["--music-request", str(path)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(stream.getvalue())["status"], "AMBIGUOUS")
            path.write_text(json.dumps({"kind": "keyboard", "notes": [128]}), encoding="utf-8")
            with redirect_stdout(StringIO()) as stream:
                code = main(["--music-request", str(path)])
            self.assertEqual(code, 2)
            self.assertEqual(json.loads(stream.getvalue())["status"], "INVALID_INPUT")
