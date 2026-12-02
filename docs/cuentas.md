# Cuentas de personas reales (Supabase)

La demo de Javi no usa Supabase: funciona igual sin claves. Las cuentas reales se guardan en la tabla `personas`.

- **Una fila por persona.** Todo lo suyo (dinero, huchas, avisos, contactos) va en la columna `datos`. Si se borra su cuenta, se borra su fila.
- **No se guardan fotos ni audios.**
- **El navegador no entra en la tabla.** Solo el backend, con `SUPABASE_SECRET_KEY`. El backend pregunta a Supabase de quién es la sesión antes de dar ningún dato.
- **La tabla tiene RLS sin políticas a propósito.** El asesor de Supabase lo enseña como información; no es un fallo.

## Ponerlo en marcha en un ordenador

1. En Supabase: *Project Settings → API Keys*.
2. Copiad en `.env` (nunca en el repo ni en un chat):
   - `SUPABASE_URL`: la dirección del proyecto (`https://….supabase.co`).
   - `SUPABASE_SECRET_KEY`: una clave secreta (`sb_secret_…`).
3. Reiniciad el backend.

Para una base de datos nueva, ejecutad los archivos de `supabase/migrations/` por orden en *SQL Editor*.

## Cambiar las tablas

Cada cambio es un archivo nuevo en `supabase/migrations/`. No se edita uno ya aplicado.

## Vaciarlo todo después de las pruebas

**No se puede deshacer.** El plan gratis no tiene copias automáticas.

1. Comprobad arriba, en Supabase, que el proyecto es el de **pruebas**.
2. Si hace falta, exportad antes lo necesario. Esa copia lleva datos de personas: guardadla protegida, nunca en el repo.
3. En *SQL Editor*: `delete from auth.users;` Borra las cuentas y, con ellas, todos sus datos.
4. Comprobad que da 0: `select count(*) from public.personas;`
5. Aparte: las copias que tengáis, ElevenLabs, Anthropic, los registros de Render y los mensajes de Telegram.

Para borrar a una sola persona: *Authentication → Users*, y eliminad su cuenta.
