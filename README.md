# Biblia IA

## Visión del producto

Una Biblia interactiva para acompañar a las personas en la iglesia y en su estudio personal. Debe permitir abrir rápidamente una cita que menciona el pastor, elegir la traducción disponible y hacer preguntas en lenguaje natural. Las respuestas de IA deben mostrar los pasajes que las respaldan, separar el texto bíblico de la explicación y reconocer cuando la Biblia no da una respuesta explícita.

## Flujo principal

1. La persona elige una versión y busca una cita, por ejemplo `Juan 3:16`.
2. Biblia IA recupera el texto exacto de esa traducción y muestra su referencia.
3. Para una pregunta como «¿Por qué dicen que Judas es ver para creer?», el sistema busca pasajes relacionados y prepara esa evidencia para el agente.
4. El agente explica el contexto, cita referencias verificables y señala qué parte es interpretación. Si la evidencia es insuficiente, pide aclaración o amplía la búsqueda; no inventa versículos.

## Memoria y agente

La memoria debe guardar preferencias explícitas (por ejemplo, traducción preferida) y el contexto de la conversación solo con controles claros para la persona. El conocimiento bíblico debe recuperarse desde archivos de traducciones identificadas, no confiarse a una memoria opaca del modelo. El agente se activa para preguntas interpretativas, búsquedas temáticas sin una cita exacta o cuando la recuperación no encuentra evidencia suficiente.

## Demo local

La demo web corre con Python y no requiere instalar dependencias:

```powershell
python app.py
```

Abre `http://localhost:8000`. Puedes buscar `Juan 3:16` y explorar palabras como `mundo`. La demo usa una muestra pequeña de versículos y lo indica en pantalla. No tiene todavía generación de respuestas ni memoria persistente. El botón de modo oscuro recuerda la preferencia en ese navegador.

## Publicar en Vercel

El frontend está en `public/` y `vercel.json` indica a Vercel que publique esa carpeta como sitio estático, sin un paso de compilación. En Vercel, crea un proyecto con **Add New → Project**, importa este repositorio y deja el **Root Directory** en `./` (raíz del repositorio). Vercel leerá la configuración incluida; no necesita ejecutar Python ni instalar dependencias para publicar la demo.

La búsqueda en la versión publicada lee `public/data/bible_demo.json` desde el navegador. `app.py` queda para ejecutar la API localmente. La IA aún no está conectada.

## Estructura del proyecto

```text
Biblia-IA/
├── app.py                    # servidor local y API de la demo
├── main.py                   # versión inicial de consola
├── README.md                 # visión, arquitectura y cómo ejecutar
├── .gitignore                # excluye caché y archivos locales
├── vercel.json               # configuración de despliegue estático
├── public/                   # archivos públicos que sirve Vercel
│   ├── index.html            # estructura de la página
│   ├── data/
│   │   ├── bible_demo.json   # pasajes de muestra
│   │   ├── bible_rv1909.json # espacio para el corpus completo
│   │   └── README.md         # formato y nota sobre licencias
│   └── static/
│       ├── css/styles.css    # estilos claro/oscuro y móvil
│       └── js/app.js         # búsqueda y preferencia del tema
├── services/
│   ├── __init__.py
│   └── bible_service.py      # búsqueda y recuperación de pasajes
```

### Cómo funciona la demo

En local, el navegador carga `public/index.html` y busca en `/api/search`; `app.py` consulta los JSON de `public/data/` mediante `services/bible_service.py`. En Vercel, `public/` se sirve como sitio estático y el navegador lee el JSON de muestra. La demo publicada no requiere terminal. Para una futura versión con IA y memoria en servidor, habrá que desplegar el backend como funciones o en un hosting que ejecute Python.

## Estado actual

`main.py` conserva la búsqueda de consola. `app.py` sirve la interfaz de `public/index.html` y consulta `services/bible_service.py`; `public/data/bible_demo.json` contiene solo un conjunto pequeño de versículos. La respuesta de IA descrita en la interfaz es una capacidad futura, aún sin conectar a un modelo. La traducción solo debe presentarse como completa cuando se cargue su corpus íntegro y se confirme su licencia de uso.

## Siguientes pasos

- Completar y validar los datos de traducciones con licencias compatibles.
- Cargar más traducciones que se puedan distribuir legalmente y activar un selector real.
- Conectar un modelo mediante un servicio que reciba pregunta, pasajes recuperados y contexto acotado.
- Mostrar referencias y permitir abrir cada pasaje; guardar preferencias y conversaciones de forma transparente.
- Añadir controles para señalar respuestas sin respaldo y evaluar la recuperación antes de publicar.
