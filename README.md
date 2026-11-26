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

## Estructura del proyecto

```text
Biblia-IA/
├── app.py                    # servidor local y API de la demo
├── main.py                   # versión inicial de consola
├── README.md                 # visión, arquitectura y cómo ejecutar
├── .gitignore                # excluye caché y archivos locales
├── data/
│   ├── bible_demo.json       # pasajes de muestra
│   ├── bible_rv1909.json     # espacio para el corpus completo
│   └── README.md             # formato y nota sobre licencias
├── services/
│   ├── __init__.py
│   └── bible_service.py      # búsqueda y recuperación de pasajes
└── web/
    ├── index.html            # estructura de la página
    └── static/
        ├── css/styles.css    # estilos claro/oscuro y móvil
        └── js/app.js         # búsqueda y preferencia del tema
```

### Cómo funciona la demo

El navegador carga `web/index.html`, sus estilos y JavaScript. Al buscar, JavaScript llama a `/api/search` en `app.py`; el servidor consulta los JSON de `data/` mediante `services/bible_service.py` y devuelve los resultados. En tu computadora debes mantener `python app.py` ejecutándose mientras usas la página. Al publicar el proyecto, el servidor se ejecuta en un hosting y quienes visiten el sitio no necesitan abrir una terminal.

## Estado actual

`main.py` conserva la búsqueda de consola. `app.py` sirve la interfaz de `web/index.html` y consulta `services/bible_service.py`; `data/bible_demo.json` contiene solo un conjunto pequeño de versículos. La respuesta de IA descrita en la interfaz es una capacidad futura, aún sin conectar a un modelo. La traducción solo debe presentarse como completa cuando se cargue su corpus íntegro y se confirme su licencia de uso.

## Siguientes pasos

- Completar y validar los datos de traducciones con licencias compatibles.
- Cargar más traducciones que se puedan distribuir legalmente y activar un selector real.
- Conectar un modelo mediante un servicio que reciba pregunta, pasajes recuperados y contexto acotado.
- Mostrar referencias y permitir abrir cada pasaje; guardar preferencias y conversaciones de forma transparente.
- Añadir controles para señalar respuestas sin respaldo y evaluar la recuperación antes de publicar.
