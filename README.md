# Willo

La voz del banco para quien la app se le hace difícil: un asistente de voz de marca blanca que explica el dinero con palabras sencillas, guía por la app del banco y avisa de posibles estafas. La persona decide.

El repositorio tiene dos partes:

| Carpeta | Qué hay |
|---|---|
| [`app/`](app) | **Lo técnico: la app.** Backend (FastAPI), pantallas de la demo, agente de voz Noa (ElevenLabs), tests y Docker. Cómo arrancarla: [`app/README.md`](app/README.md). |
| [`proyecto/`](proyecto) | **Todo lo demás.** Web, presentación, marca y documentos (plan de negocio, Canvas, estudio de precios y diseño de la demo). Índice: [`proyecto/README.md`](proyecto/README.md). |

- Demo: https://willo-sfh4.onrender.com/demo/banco
- Web: https://willo.willo-admin.workers.dev/

`wrangler.jsonc` está en la raíz solo para las versiones de prueba de Cloudflare; la web está en `proyecto/web`.
