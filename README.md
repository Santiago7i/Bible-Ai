# Biblia IA

Buscador bíblico y asistente de estudio en español. La demo usa el corpus JSON del repositorio [aruljohn/Reina-Valera](https://github.com/aruljohn/Reina-Valera), identificado aquí como Reina-Valera 1865 según la revisión del proyecto. El upstream confirma que contiene 66 libros en archivos JSON y que su fuente es USFM, pero no nombra el año de revisión en el README; por eso la edición y los derechos del texto siguen documentados como pendientes de verificación independiente.

## Flujo de búsqueda y uso de IA

- Las búsquedas exactas, por capítulo, por palabras y por temas consultan un índice SQLite local con 66 libros y 31.099 versículos. Un glosario mantenido en `data/bible_topics.json` asocia expresiones populares como «diez mandamientos», «no matarás», «anticristo», «jinetes», «sellos» y «plagas» con pasajes pertinentes. Las búsquedas no llaman a DeepSeek y no consumen sus tokens.
- La IA se llama solo cuando la persona pulsa **Explicar con IA y abrir chat** o envía un mensaje en la conversación. Cada mensaje genera una solicitud al proveedor y puede consumir tokens.
- La API recupera pasajes pertinentes y contexto cercano del mismo corpus antes de pedir una explicación. No manda la Biblia completa al modelo.
- El índice `data/rv1865.sqlite` está fuera de `public/`; el navegador no descarga la Biblia completa.

## Ejecutar localmente

Necesitas Python 3.10 o posterior. El índice ya está incluido. Para regenerarlo desde los JSON originales:

```powershell
python scripts/import_rv1865.py
```

Inicia la app:

```powershell
python app.py
```

Abre `http://localhost:8000`. Puedes probar `Juan 3:16`, `Juan 3`, `un versículo de Juan sobre la vida` o `falta de sabiduría`. El modo oscuro recuerda la preferencia del navegador.

El chat requiere `DEEPSEEK_API_KEY` en el entorno del servidor. `DEEPSEEK_MODEL` es opcional y por defecto usa `deepseek-flash`. Nunca pongas la clave en HTML, JavaScript ni en el repositorio. La búsqueda bíblica continúa disponible si la IA no está configurada.

## Arquitectura

```text
public/                  Interfaz estática (HTML, CSS, JavaScript)
api/search.py            Búsqueda local sin proveedor de IA
api/ask.py               Explicación y chat que llaman a DeepSeek
services/bible_service.py Consulta de referencias y recuperación de contexto
services/agent_service.py Prompt teológico-pastoral y conexión con DeepSeek
data/sources/            JSON originales del upstream y su atribución
data/rv1865.sqlite       Índice generado, usado por búsqueda y por el agente
data/bible_topics.json  Sinónimos y temas con referencias bíblicas
scripts/import_rv1865.py Regeneración del índice SQLite
```

Localmente, `app.py` sirve la interfaz y las rutas `/api/search`, `/api/versions` y `/api/ask`. En Vercel, el frontend sale de `public/`; `api/search.py` y `api/ask.py` cargan el índice SQLite incluido en la función. No se requiere un workflow de GitHub Actions para esta configuración.

## Prompt del asistente

El agente se presenta como asistente de estudio bíblico con método teológico responsable y tono pastoral, no como un teólogo humano con credenciales. Debe atender al contexto, distinguir texto e interpretación, tratar con calidez las inquietudes personales, no asumir una tradición denominacional y citar únicamente evidencia recuperada de RV1865. En seguimientos, vuelve a buscar pasajes relacionados y combina esa evidencia con el contexto inicial.

## Fuente y derechos

Los archivos originales están en `data/sources/`. El upstream los describe como Reina-Valera en JSON y señala que proceden de USFM. Su archivo `LICENSE` incluye MIT, pero esa licencia no basta para confirmar por sí sola los derechos del texto bíblico subyacente. Antes de publicar el corpus para una aplicación comercial, verifica titularidad, condiciones de distribución y atribución aplicables a la edición exacta. La futura Reina-Valera 1960 requerirá una verificación y autorización aparte.
