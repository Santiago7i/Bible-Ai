# Biblia IA

## Visión del producto

Una Biblia interactiva para acompañar a las personas en la iglesia y en su estudio personal. Debe permitir abrir rápidamente una cita que menciona el pastor, elegir la traducción disponible y hacer preguntas en lenguaje natural. Las respuestas de IA deben mostrar los pasajes que las respaldan, separar el texto bíblico de la explicación y reconocer cuando la Biblia no da una respuesta explícita.

## Flujo principal

1. La persona elige una versión y busca una cita, por ejemplo `Juan 3:16`.
2. Biblia IA recupera el texto exacto de esa traducción y muestra su referencia.
3. Si la persona describe lo que recuerda, por ejemplo «un versículo sobre falta de sabiduría», el buscador sugiere candidatos como Santiago 1:5.
4. La persona inicia un chat de estudio con tono pastoral y hace preguntas de seguimiento. El servidor envía al modelo la conversación reciente y los candidatos recuperados; la interfaz conserva visibles las citas que sirven de evidencia.

## Memoria y agente

La memoria debe guardar preferencias explícitas (por ejemplo, traducción preferida) y el contexto de la conversación solo con controles claros para la persona. El conocimiento bíblico debe recuperarse desde archivos de traducciones identificadas, no confiarse a una memoria opaca del modelo. El agente se activa para preguntas interpretativas, búsquedas temáticas sin una cita exacta o cuando la recuperación no encuentra evidencia suficiente.

## Demo local

La demo web corre con Python y no requiere instalar dependencias:

```powershell
python app.py
```

Abre `http://localhost:8000`. Prueba `Juan 3:16` o la descripción «como es el versiculo que dice algo sobre que si uno hace falta de sabiduria». La búsqueda de pasajes funciona sin claves externas. Para generar explicaciones con IA, define `DEEPSEEK_API_KEY` en el entorno del servidor; puedes cambiar el modelo con `DEEPSEEK_MODEL` (por defecto `deepseek-flash`). No guardes la clave en archivos públicos ni en JavaScript. El modo oscuro recuerda la preferencia en ese navegador.

## Publicar en Vercel

El frontend está en `public/` y `vercel.json` indica a Vercel que publique esa carpeta como sitio estático. `api/ask.py` es la función Python que prepara evidencia y llama al modelo cuando la persona lo solicita. En Vercel, importa este repositorio con **Add New → Project** y deja el **Root Directory** en la raíz del repositorio. Después agrega `DEEPSEEK_API_KEY` en **Project Settings → Environment Variables**; selecciona Production (y Preview si lo usas). `DEEPSEEK_MODEL` es opcional y por defecto usa `deepseek-flash`. La clave permanece en el servidor.

Cada turno del chat usa la API de DeepSeek y se cobra según la cuenta y el modelo configurado. Después de guardar o cambiar una variable en Vercel, vuelve a desplegar el proyecto para que la función la reciba.

## Estructura del proyecto

```text
Biblia-IA/
├── app.py                    # servidor local y API de la demo
├── api/
│   └── ask.py                # Vercel Function para explicaciones con IA
├── main.py                   # versión inicial de consola
├── README.md                 # visión, arquitectura y cómo ejecutar
├── .gitignore                # excluye caché y archivos locales
├── vercel.json               # configuración de despliegue estático
├── public/                   # archivos públicos que sirve Vercel
│   ├── index.html            # estructura de la página
│   ├── data/
│   │   ├── catalog.json      # catálogo y estado de la muestra
│   │   ├── bible_demo.json   # pasajes de prueba y temas de búsqueda
│   │   └── README.md         # formato y nota sobre licencias
│   └── static/
│       ├── css/styles.css    # estilos claro/oscuro y móvil
│       └── js/app.js         # búsqueda y preferencia del tema
├── services/
│   ├── __init__.py
│   ├── bible_service.py      # búsqueda y recuperación de pasajes
│   └── agent_service.py      # llamada opcional y limitada por evidencia
└── tests/
    ├── test_bible_service.py # referencias y búsqueda descriptiva
    └── test_agent_service.py # evidencia y respuesta simulada
```

### Cómo funciona la demo

En local, el navegador carga `public/index.html`; `app.py` sirve `/api/search` y `/api/ask`. En Vercel, el navegador lee los archivos estáticos de `public/` y `/api/ask` corre como función Python. Los versículos del mismo libro y capítulo aparecen agrupados. El chat mantiene hasta cuatro intercambios en memoria del navegador y manda al servidor el historial junto con los pasajes recuperados por la búsqueda inicial. El historial se pierde al recargar o iniciar otra búsqueda; no hay memoria persistente.

## Estado actual

`main.py` conserva la búsqueda de consola. La muestra contiene referencias conocidas más Santiago 1:5, cuyo texto fue aportado por el usuario. El catálogo marca la traducción, la fuente y la licencia como pendientes de verificación. No representa una Biblia completa ni una traducción confirmada.

## Pruebas

Ejecuta las pruebas locales con:

```powershell
python -m unittest discover -s tests -v
```

Las pruebas simulan la respuesta del modelo; no hacen llamadas externas ni requieren una clave de API.

## Siguientes pasos

- Verificar la procedencia, traducción y licencia de cada corpus antes de ampliar la muestra.
- Añadir pruebas de evaluación con paráfrasis, sinónimos y consultas sin resultados.
- Configurar el secreto de API en Vercel y desplegar la función de explicación.
- Mostrar referencias y permitir abrir cada pasaje; guardar preferencias y conversaciones de forma transparente.
- Añadir controles para señalar respuestas sin respaldo y evaluar la recuperación antes de publicar.
