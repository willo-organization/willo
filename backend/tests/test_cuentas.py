"""Cuentas en Supabase: cada una ve solo lo suyo, se guarda de verdad y no toca la demo."""

import json
from datetime import date

import httpx
import pytest

from app import cuentas
from app.main import app
from app.store import store

A = "11111111-1111-4111-8111-111111111111"
B = "22222222-2222-4222-8222-222222222222"


class SupabaseFalso:
    """Lo justo de Supabase: sesiones y la tabla `personas`."""

    def __init__(self):
        self.filas, self.caido, self.falla_al_guardar, self.otro_movil = {}, False, False, False

    def __call__(self, r: httpx.Request) -> httpx.Response:
        if self.caido:
            raise httpx.ConnectError("caído")
        assert r.headers["apikey"] == "clave-de-prueba"
        if r.url.path == "/auth/v1/user":
            usuario = {"Bearer sesion-a": A, "Bearer sesion-b": B}.get(r.headers["authorization"])
            return httpx.Response(200, json={"id": usuario}) if usuario else httpx.Response(401, json={})
        if r.method == "POST":
            cuerpo = json.loads(r.content)
            self.filas.setdefault(cuerpo["id"], {"datos": cuerpo["datos"], "version": 1})
            return httpx.Response(201)
        fila = self.filas.get(r.url.params["id"].removeprefix("eq."))
        if r.method == "GET":
            return httpx.Response(200, json=[fila] if fila else [])
        if self.falla_al_guardar:
            return httpx.Response(500)
        if self.otro_movil:
            fila["version"] += 1
        if r.url.params["version"] != f"eq.{fila['version']}":
            return httpx.Response(200, json=[])
        cuerpo = json.loads(r.content)
        fila.update(datos=cuerpo["datos"], version=cuerpo["version"])
        return httpx.Response(200, json=[fila])


@pytest.fixture()
def supabase(monkeypatch):
    falso = SupabaseFalso()
    monkeypatch.setenv("SUPABASE_URL", "https://prueba.supabase.co")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "clave-de-prueba")
    monkeypatch.setattr(cuentas, "_cliente", lambda: httpx.AsyncClient(
        transport=httpx.MockTransport(falso), base_url="https://prueba.supabase.co",
        headers={"apikey": "clave-de-prueba"}))
    return falso


def sesion(quien):
    return {"Authorization": f"Bearer sesion-{quien}"}


META = {"nombre": "Bici", "importe": 120}


def test_se_guarda_y_sigue_ahi_al_reiniciar_el_servidor(client, supabase):
    assert client.post(f"/api/personas/{A}/metas", json=META, headers=sesion("a")).status_code < 300
    store.reset()  # lo que pasa en la memoria cuando el servidor se reinicia
    metas = client.get(f"/api/personas/{A}/metas", headers=sesion("a")).json()
    assert "Bici" in json.dumps(metas)
    assert supabase.filas[A]["version"] == 2


def test_leer_no_guarda(client, supabase):
    client.get(f"/api/personas/{A}/metas", headers=sesion("a"))
    assert supabase.filas[A]["version"] == 1


@pytest.mark.parametrize("cabeceras", [{}, {"Authorization": "Bearer caducada"}, {"Authorization": "x"}, sesion("b")])
def test_nadie_entra_en_la_cuenta_de_otro(client, supabase, cabeceras):
    r = client.post(f"/api/personas/{A}/metas", json=META, headers=cabeceras)
    assert r.status_code == 401
    assert supabase.filas == {}


def test_cada_cuenta_ve_solo_lo_suyo(client, supabase):
    client.post(f"/api/personas/{A}/metas", json=META, headers=sesion("a"))
    assert "Bici" not in client.get(f"/api/personas/{B}/metas", headers=sesion("b")).text
    assert "Bici" not in client.get("/api/personas/javi/metas").text
    assert A not in client.get("/api/personas").text


def test_una_cuenta_nueva_empieza_vacia_y_ninguna_pantalla_falla(client, supabase):
    rutas = [r.path for r in app.routes if "{persona_id}" in getattr(r, "path", "")
             and "GET" in r.methods and r.path.count("{") == 1]
    assert len(rutas) > 8
    for ruta in rutas:
        r = client.get(ruta.replace("{persona_id}", A), headers=sesion("a"))
        assert r.status_code < 500, (ruta, r.text)
    cuenta = client.get(f"/api/personas/{A}/cuenta", headers=sesion("a")).json()
    assert (cuenta["total"], cuenta["movimientos"]) == (0, [])


def test_usa_la_fecha_real_y_la_demo_la_fijada(client, supabase):
    assert client.get(f"/api/personas/{A}/presupuesto", headers=sesion("a")).json()["fecha"] == date.today().isoformat()
    assert client.get("/api/personas/javi/presupuesto").json()["fecha"] == "2026-11-08"


def test_dos_moviles_a_la_vez_no_se_pisan(client, supabase):
    supabase.otro_movil = True
    r = client.post(f"/api/personas/{A}/metas", json=META, headers=sesion("a"))
    assert (r.status_code, r.json()["error"]) == (409, "cambiado")
    assert supabase.filas[A]["datos"]["metas"] == []


def test_si_no_se_guarda_no_dice_que_si(client, supabase):
    supabase.falla_al_guardar = True
    r = client.post(f"/api/personas/{A}/metas", json=META, headers=sesion("a"))
    assert (r.status_code, r.json()["error"]) == (503, "no_guardado")


def test_supabase_caido_no_rompe_la_demo(client, supabase):
    supabase.caido = True
    assert client.get(f"/api/personas/{A}/metas", headers=sesion("a")).status_code == 503
    assert client.get("/api/personas/javi/metas").status_code == 200


def test_sin_claves_las_cuentas_estan_cerradas(client, monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "")
    assert client.get(f"/api/personas/{A}/metas", headers=sesion("a")).status_code == 503


def test_recargar_no_reinicia_el_circulo_de_una_cuenta(client, supabase):
    assert client.post(f"/api/personas/{A}/confianza/reiniciar", headers=sesion("a")).status_code == 404


def test_los_avisos_de_una_cuenta_no_van_al_chat_de_la_demo(monkeypatch):
    from app import notify
    from app.store import cuenta_actual
    enviados = []
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "bot")
    monkeypatch.setenv("TELEGRAM_CHAT_ID_DEMO", "demo")
    monkeypatch.setattr(notify.httpx, "post", lambda *a, **k: enviados.append(k["json"]["chat_id"]))
    notify._telegram({}, "de la demo")
    ficha = cuenta_actual.set(cuentas.nueva_persona(A))
    notify._telegram({}, "de una cuenta")
    cuenta_actual.reset(ficha)
    assert enviados == ["demo"]
