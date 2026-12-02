"""Cuentas de personas reales, guardadas en Supabase (tabla `personas`).

La demo (Javi, Lucía) no pasa por aquí: sigue en memoria, como siempre.
Cada petición lee la cuenta, deja que la ruta trabaje con ella y guarda si algo ha cambiado.
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from typing import Any

import httpx

_RUTA = re.compile(r"^/api/personas/([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})(?:/|$)")


class SinSesion(Exception):
    """No hay sesión, ha caducado o es de otra persona."""


class Conflicto(Exception):
    """Otro móvil ha guardado antes: no se pisa lo suyo."""


def id_de_ruta(ruta: str) -> str | None:
    """El id de la cuenta si la ruta es de una cuenta real. Las de la demo ("javi") devuelven None."""
    m = _RUTA.match(ruta)
    return m.group(1) if m else None


def configurado() -> bool:
    return bool(os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_SECRET_KEY"))


def nueva_persona(persona_id: str) -> dict[str, Any]:
    """Una cuenta recién creada empieza vacía: ni dinero, ni movimientos, ni personas de apoyo."""
    return {"id": persona_id, "nombre": "", "tipo": "adulto", "saldo_inicial_anio": 0.0,
            "ingresos_mensuales": [], "gastos_recurrentes": [], "movimientos": [],
            "huchas": [{"id": "mis_cosas", "nombre": "Para tus cosas", "pictograma": "bolsa", "limite_mensual": 0.0}],
            "destinatarios_conocidos": [], "circulo_apoyo": [], "metas": [], "contactos": [],
            "decisiones": [], "avisos": [], "compras_pendientes": []}


def _cliente() -> httpx.AsyncClient:
    """Los tests sustituyen esta función."""
    return httpx.AsyncClient(base_url=os.environ["SUPABASE_URL"].rstrip("/"), timeout=10,
                             headers={"apikey": os.environ["SUPABASE_SECRET_KEY"]})


async def comprobar_sesion(persona_id: str, autorizacion: str | None) -> None:
    """Pregunta a Supabase de quién es la sesión. Solo vale la de la propia persona."""
    if not autorizacion or not autorizacion.startswith("Bearer "):
        raise SinSesion
    async with _cliente() as c:
        r = await c.get("/auth/v1/user", headers={"Authorization": autorizacion})
    if r.status_code in (401, 403):
        raise SinSesion
    r.raise_for_status()
    if r.json().get("id") != persona_id:
        raise SinSesion


async def cargar(persona_id: str) -> tuple[dict[str, Any], int]:
    """Los datos de la cuenta y su versión. La primera vez, la crea vacía."""
    async with _cliente() as c:
        filas = await _leer(c, persona_id)
        if not filas:
            r = await c.post("/rest/v1/personas", json={"id": persona_id, "datos": nueva_persona(persona_id)},
                             headers={"Prefer": "resolution=ignore-duplicates"})  # dos móviles a la vez
            r.raise_for_status()
            filas = await _leer(c, persona_id)
    return filas[0]["datos"], filas[0]["version"]


async def _leer(c: httpx.AsyncClient, persona_id: str) -> list[dict[str, Any]]:
    r = await c.get("/rest/v1/personas", params={"id": f"eq.{persona_id}", "select": "datos,version"})
    r.raise_for_status()
    return r.json()


async def guardar(datos: dict[str, Any], version: int) -> None:
    async with _cliente() as c:
        r = await c.patch("/rest/v1/personas", params={"id": f"eq.{datos['id']}", "version": f"eq.{version}"},
                          json={"datos": datos, "version": version + 1,
                                "actualizado": datetime.now(timezone.utc).isoformat()},
                          headers={"Prefer": "return=representation"})
    r.raise_for_status()
    if not r.json():
        raise Conflicto
