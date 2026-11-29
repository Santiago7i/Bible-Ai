# Datos RV1865

- Repositorio de origen: https://github.com/aruljohn/Reina-Valera
- El README upstream dice que hay 66 libros JSON y que los archivos provienen de USFM.
- El año 1865 es la identificación usada por este proyecto tras revisar el texto; el README upstream no documenta el año de revisión. Mantener esta salvedad hasta verificar una fuente primaria de la edición.
- Atribución del repositorio: Arul John, conforme al archivo `data/sources/LICENSE`.
- La licencia MIT del repositorio identifica el software y la documentación del repositorio. No asumir que resuelve por sí sola los derechos de la transcripción bíblica que contiene.
- `rv1865.sqlite` es un índice generado a partir de los archivos JSON. Regenerar con `python scripts/import_rv1865.py`.
- `bible_topics.json` es un índice editorial pequeño: relaciona expresiones populares y sinónimos con pasajes seleccionados (incluidos anticristo, jinetes y sellos); no sustituye ni altera el texto bíblico.
- Versículos incluidos en el índice: 31.099. No se incorporan embeddings ni se envía el corpus completo al proveedor de IA.
