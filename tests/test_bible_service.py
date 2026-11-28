import unittest

from services.bible_service import (
    buscar_contexto,
    buscar_referencia,
    preparar_pregunta,
    versiones_disponibles,
)


class BibleSearchTests(unittest.TestCase):
    def test_reference_finds_james_1_5(self):
        verses = buscar_referencia("Santiago 1:5", "rv1865")
        self.assertEqual([(v["book"], v["chapter"], v["verse"]) for v in verses], [("Santiago", 1, 5)])

    def test_reference_ignores_case_and_accents(self):
        self.assertEqual(buscar_referencia("sAnTiAgO 1.5", "rv1865")[0]["book"], "Santiago")

    def test_reference_accepts_space_between_chapter_and_verse(self):
        verse = buscar_referencia("mateo 7 7", "rv1865")
        self.assertEqual((verse[0]["book"], verse[0]["chapter"], verse[0]["verse"]), ("Mateo", 7, 7))

    def test_descriptive_question_suggests_james_1_5(self):
        query = "como es el versiculo que dice algo sobre que si uno hace falta de sabiduria"
        result = preparar_pregunta(query, "rv1865")
        self.assertEqual(result["match_type"], "description")
        self.assertTrue(result["needs_agent"])
        self.assertTrue(any((v["book"], v["verse"]) == ("Santiago", 5) for v in result["evidence"]))

    def test_topic_search_finds_james_1_5(self):
        verses = buscar_contexto("cuando me falta sabiduría, qué hago", "rv1865")
        self.assertEqual((verses[0]["book"], verses[0]["verse"]), ("Santiago", 5))

    def test_descriptive_question_does_not_return_verses_for_generic_word_god(self):
        verses = buscar_contexto(
            "como es eso de falta de sabiduria pedirsela a Dios sin dudar nada", "rv1865"
        )
        self.assertEqual([(verse["book"], verse["chapter"], verse["verse"]) for verse in verses], [
            ("Santiago", 1, 5),
        ])

    def test_nothing_will_be_lacking_query_still_finds_psalm_23(self):
        verses = buscar_contexto("nada me faltará", "rv1865")
        self.assertEqual((verses[0]["book"], verses[0]["chapter"], verses[0]["verse"]), ("Salmos", 23, 1))

    def test_existing_famous_references_remain_searchable(self):
        for reference, book, chapter, verse in [
            ("Juan 3:16", "Juan", 3, 16),
            ("Salmo 23:1", "Salmos", 23, 1),
            ("Filipenses 4:13", "Filipenses", 4, 13),
            ("Mateo 11:28", "Mateo", 11, 28),
        ]:
            with self.subTest(reference=reference):
                result = buscar_referencia(reference, "rv1865")
                self.assertTrue(result)
                self.assertEqual((result[0]["book"], result[0]["chapter"], result[0]["verse"]), (book, chapter, verse))

    def test_catalog_declares_rv1865_and_pending_text_rights(self):
        versions = versiones_disponibles()
        self.assertEqual([version["id"] for version in versions], ["rv1865"])
        self.assertIn("MIT", versions[0]["license_status"])

    def test_unrelated_query_returns_no_candidates(self):
        self.assertEqual(buscar_contexto("capital de Francia", "rv1865"), [])


if __name__ == "__main__":
    unittest.main()
