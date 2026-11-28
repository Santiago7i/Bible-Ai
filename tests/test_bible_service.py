import unittest

from services.bible_service import (
    buscar_contexto,
    buscar_referencia,
    preparar_pregunta,
    versiones_disponibles,
)


class BibleSearchTests(unittest.TestCase):
    def test_reference_finds_james_1_5(self):
        verses = buscar_referencia("Santiago 1:5", "demo-es")
        self.assertEqual([(v["book"], v["chapter"], v["verse"]) for v in verses], [("Santiago", 1, 5)])

    def test_reference_ignores_case_and_accents(self):
        self.assertEqual(buscar_referencia("sAnTiAgO 1.5", "demo-es")[0]["book"], "Santiago")

    def test_descriptive_question_suggests_james_1_5(self):
        query = "como es el versiculo que dice algo sobre que si uno hace falta de sabiduria"
        result = preparar_pregunta(query, "demo-es")
        self.assertEqual(result["match_type"], "description")
        self.assertTrue(result["needs_agent"])
        self.assertEqual((result["evidence"][0]["book"], result["evidence"][0]["verse"]), ("Santiago", 5))

    def test_topic_search_finds_james_1_5(self):
        verses = buscar_contexto("cuando me falta sabiduría, qué hago", "demo-es")
        self.assertEqual((verses[0]["book"], verses[0]["verse"]), ("Santiago", 5))

    def test_descriptive_question_does_not_return_verses_for_generic_word_god(self):
        verses = buscar_contexto(
            "como es eso de falta de sabiduria pedirsela a Dios sin dudar nada", "demo-es"
        )
        self.assertEqual([(verse["book"], verse["chapter"], verse["verse"]) for verse in verses], [
            ("Santiago", 1, 5),
            ("Santiago", 1, 6),
        ])

    def test_nothing_will_be_lacking_query_still_finds_psalm_23(self):
        verses = buscar_contexto("nada me faltará", "demo-es")
        self.assertEqual((verses[0]["book"], verses[0]["chapter"], verses[0]["verse"]), ("Salmos", 23, 1))

    def test_existing_famous_references_remain_searchable(self):
        for reference, book, chapter, verse in [
            ("Juan 3:16", "Juan", 3, 16),
            ("Salmo 23:1", "Salmos", 23, 1),
            ("Filipenses 4:13", "Filipenses", 4, 13),
            ("Mateo 11:28", "Mateo", 11, 28),
        ]:
            with self.subTest(reference=reference):
                result = buscar_referencia(reference, "demo-es")
                self.assertTrue(result)
                self.assertEqual((result[0]["book"], result[0]["chapter"], result[0]["verse"]), (book, chapter, verse))

    def test_catalog_marks_sample_as_unverified(self):
        versions = versiones_disponibles()
        self.assertEqual([version["id"] for version in versions], ["demo-es"])
        self.assertIn("Pendiente", versions[0]["license_status"])

    def test_unrelated_query_returns_no_candidates(self):
        self.assertEqual(buscar_contexto("capital de Francia", "demo-es"), [])


if __name__ == "__main__":
    unittest.main()
