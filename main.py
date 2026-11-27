import json
import re
from pathlib import Path


def cargar_biblia():
    ruta = Path(__file__).resolve().parent / "public" / "data" / "bible_demo.json"
    with ruta.open("r", encoding="utf-8") as archivo:
        return json.load(archivo)


def mostrar_versiculo(versiculo):

    print(
        f"\n📖 {versiculo['book']} "
        f"{versiculo['chapter']}:{versiculo['verse']}"
    )

    print(versiculo["text"])


def buscar_referencia(biblia, libro, capitulo, versiculo):

    resultados = []

    for item in biblia:

        if (
            item["book"].lower() == libro.lower()
            and item["chapter"] == capitulo
            and item["verse"] == versiculo
        ):
            resultados.append(item)

    return resultados


def interpretar_referencia(pregunta):

    pregunta = pregunta.strip().lower()

    palabras_a_quitar = [
        "capítulo",
        "capitulo",
        "cap.",
        "cap",
        "versículo",
        "versiculo",
        "vers.",
        "vers"
    ]

    for palabra in palabras_a_quitar:
        pregunta = pregunta.replace(palabra, " ")

    pregunta = pregunta.replace(":", " ")
    pregunta = pregunta.replace("-", " ")

    pregunta = " ".join(pregunta.split())

    # -------------------------------
    # Juan 3 16
    # Juan 3:16
    # -------------------------------

    patron = r"^(.+?)\s+(\d+)\s+(\d+)$"

    coincidencia = re.match(patron, pregunta)

    if coincidencia:

        libro = coincidencia.group(1).strip()
        capitulo = int(coincidencia.group(2))
        versiculo = int(coincidencia.group(3))

        return libro, capitulo, versiculo

    # -------------------------------
    # Juan316
    # -------------------------------

    patron_junto = r"^([a-záéíóúñ]+)(\d+)$"

    coincidencia = re.match(patron_junto, pregunta)

    if coincidencia:

        libro = coincidencia.group(1).strip()
        numeros = coincidencia.group(2)

        for posicion in range(1, len(numeros)):

            capitulo = int(numeros[:posicion])
            versiculo = int(numeros[posicion:])

            return libro, capitulo, versiculo

    return None


def buscar_por_texto(biblia, consulta):

    resultados = []

    # Convertimos la consulta en palabras
    palabras = consulta.lower().split()

    for versiculo in biblia:

        texto = versiculo["text"].lower()

        coincidencias = 0

        for palabra in palabras:

            if palabra in texto:
                coincidencias += 1

        if coincidencias > 0:

            resultados.append(
                (coincidencias, versiculo)
            )

    # Ordenamos por cantidad de coincidencias
    resultados.sort(
        key=lambda resultado: resultado[0],
        reverse=True
    )

    # Devolvemos solamente los versículos
    return [
        resultado[1]
        for resultado in resultados[:5]
    ]


def main():

    biblia = cargar_biblia()

    print("================================")
    print("        📖 BIBLIA IA v0.2")
    print("================================")

    print("\nPuedes escribir:")
    print("• Juan 3:16")
    print("• Juan 3 16")
    print("• Juan316")
    print("• Una palabra o frase")
    print("\nEscribe 'salir' para terminar.\n")

    while True:

        pregunta = input("Tú: ")

        if pregunta.lower() == "salir":

            print("\nHasta luego 👋")
            break

        print("\n🤖 Estoy buscando...\n")

        # Intentamos detectar una referencia
        referencia = interpretar_referencia(pregunta)

        if referencia:

            libro, capitulo, versiculo = referencia

            resultados = buscar_referencia(
                biblia,
                libro,
                capitulo,
                versiculo
            )

            if resultados:

                print("📖 Encontré esta referencia:")

                for resultado in resultados:
                    mostrar_versiculo(resultado)

            else:

                print(
                    "🤖 No encontré esa referencia "
                    "en mi Biblia."
                )

        else:

            # Si no es referencia,
            # buscamos dentro del texto bíblico

            resultados = buscar_por_texto(
                biblia,
                pregunta
            )

            if resultados:

                print("📖 Encontré estos versículos:")

                for resultado in resultados:
                    mostrar_versiculo(resultado)

            else:

                print(
                    "🤖 No encontré resultados "
                    "relacionados."
                )

        print()


if __name__ == "__main__":
    main()
