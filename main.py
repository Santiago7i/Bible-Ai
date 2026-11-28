"""Buscador de consola RV1865; las búsquedas no llaman a la IA."""

from services.bible_service import preparar_pregunta


def main():
    print("Biblia IA · Reina-Valera 1865 · búsqueda local sin IA")
    print("Prueba: Juan 3:16, Juan 3, o una descripción como ‘falta de sabiduría’.")
    print("Escribe ‘salir’ para terminar.\n")
    while True:
        question = input("Tú: ").strip()
        if question.casefold() == "salir":
            print("Hasta luego.")
            return
        if not question:
            continue
        try:
            result = preparar_pregunta(question)
        except OSError as error:
            print(f"No pude abrir el índice bíblico: {error}")
            continue
        verses = result["evidence"]
        if not verses:
            print("No encontré coincidencias. Prueba con un libro, capítulo o palabras del texto.\n")
            continue
        for verse in verses:
            print(f"\n{verse['book']} {verse['chapter']}:{verse['verse']}")
            print(verse["text"])
        print()


if __name__ == "__main__":
    main()
