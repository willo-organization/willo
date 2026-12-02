"""Modelo de precios de Willo. Todas las cifras del documento salen de aquí.
Ejecutar: python modelo_precios.py  (imprime las tablas y comprueba los totales)."""

USD_EUR = 0.89  # tipo usado en el plan de negocio

# ---------- 1. Coste por usuario activo al mes (suelo) ----------
# Voz todo incluido (ElevenLabs Agents 0,08 $/min + LLM), en $/min, y minutos de voz al mes.
ESCENARIOS_COSTE = {
    "bajo": {"usd_min": 0.05, "min_mes": 8},     # tarifa enterprise con descuento, uso ligero
    "base": {"usd_min": 0.09, "min_mes": 12.5},  # 0,08 $ ElevenLabs + 0,01 $ LLM; 5 conversaciones de 2,5 min
    "alto": {"usd_min": 0.15, "min_mes": 30},    # pila más cara y uso intensivo
}
OTROS_EUR = 0.04  # lectura de documentos con IA (~2 al mes) + alojamiento, por usuario


def coste_usuario(e):
    return e["usd_min"] * USD_EUR * e["min_mes"] + OTROS_EUR


# ---------- 2. Valor para el banco por usuario activo al mes (techo) ----------
CONTACTO_AGENTE_EUR = 4.00 * USD_EUR   # Bain: ~4 $ por interacción con cajero o agente
CONTACTO_MOVIL_EUR = 0.10 * USD_EUR    # Bain: ~0,10 $ por interacción móvil
AHORRO_CONTACTO = CONTACTO_AGENTE_EUR - CONTACTO_MOVIL_EUR
PERDIDA_FRAUDE = 1_140_000 / 134       # Policía Nacional: >1,14 M€ en 134 estafas por suplantación
PREVENCION = 0.25                      # supuesto: Willo evita 1 de cada 4 casos
MARGEN_CLIENTE_ANUAL = 16_270e6 / 20.7e6  # CaixaBank 2025: margen bruto / clientes

ESCENARIOS_VALOR = {
    #            contactos evitados/mes, incidencia anual de fraude, menos bajas (puntos)
    "prudente":  {"contactos": 0.25, "fraude": 0.0005, "bajas": 0.0025},
    "base":      {"contactos": 0.75, "fraude": 0.0010, "bajas": 0.0050},
    "optimista": {"contactos": 1.50, "fraude": 0.0020, "bajas": 0.0100},
}


def valor_usuario(v):
    contactos = v["contactos"] * AHORRO_CONTACTO
    fraude = PERDIDA_FRAUDE * v["fraude"] * PREVENCION / 12
    bajas = v["bajas"] * MARGEN_CLIENTE_ANUAL / 12
    return contactos, fraude, bajas, contactos + fraude + bajas


# ---------- 3. Referencias de mercado, por usuario al mes ----------
CONVERSACIONES_MES = 5
REFERENCIAS = {
    "Kore.ai (0,20 $ por sesión)": 0.20 * CONVERSACIONES_MES * USD_EUR,
    "Salesforce Agentforce (2 $ por conversación)": 2.00 * CONVERSACIONES_MES * USD_EUR,
    "Agentes de voz de empresa (0,50 $/min)": 0.50 * 12.5 * USD_EUR,
}

# ---------- 4. Precio propuesto ----------
TRAMOS = [(25_000, 2.20), (100_000, 1.95), (float("inf"), 1.70)]  # usuarios activos hasta, €/usuario
CUOTA = 2_000
IMPLANTACION = 25_000
PILOTO = 15_000
MIN_INCLUIDOS = 15
MIN_EXTRA = 0.12
FIJO_POR_BANCO = 0.3 * 4_200 + 300 + 200  # 0,3 ingenieros (coste empresa) + auditorías + infraestructura


def factura_mensual(usuarios):
    total, previo = CUOTA, 0
    for hasta, precio in TRAMOS:
        n = min(usuarios, hasta) - previo
        if n <= 0:
            break
        total += n * precio
        previo = hasta
    return total


def ejemplo(nombre, mayores, adopcion, escenario_coste="base", escenario_valor="base"):
    usuarios = round(mayores * adopcion)
    factura = factura_mensual(usuarios)
    coste = usuarios * coste_usuario(ESCENARIOS_COSTE[escenario_coste]) + FIJO_POR_BANCO
    valor = usuarios * valor_usuario(ESCENARIOS_VALOR[escenario_valor])[3]
    return dict(nombre=nombre, usuarios=usuarios, factura=factura, anual=factura * 12,
                margen=(factura - coste) / factura, valor=valor, neto_banco=valor - factura)


if __name__ == "__main__":
    print("COSTE POR USUARIO")
    for k, e in ESCENARIOS_COSTE.items():
        print(f"  {k}: {e['usd_min'] * USD_EUR:.3f} €/min x {e['min_mes']} min + {OTROS_EUR} = {coste_usuario(e):.2f} €")
    print(f"VALOR (ahorro por contacto {AHORRO_CONTACTO:.2f} €, pérdida por fraude {PERDIDA_FRAUDE:,.0f} €, margen cliente {MARGEN_CLIENTE_ANUAL:.0f} €/año)")
    for k, v in ESCENARIOS_VALOR.items():
        c, f, b, t = valor_usuario(v)
        print(f"  {k}: contactos {c:.2f} + fraude {f:.2f} + bajas {b:.2f} = {t:.2f} €")
    print("REFERENCIAS")
    for k, r in REFERENCIAS.items():
        print(f"  {k}: {r:.2f} €")
    base_coste = coste_usuario(ESCENARIOS_COSTE["base"])
    for p in (1.70, 1.95, 2.20, 2.40):
        print(f"PRECIO {p}: margen base {(p - base_coste) / p:.0%}, valor base / precio {valor_usuario(ESCENARIOS_VALOR['base'])[3] / p:.2f}x")
    print(f"FIJO POR BANCO {FIJO_POR_BANCO:.0f} €/mes; minuto extra margen {(MIN_EXTRA - 0.09 * USD_EUR) / MIN_EXTRA:.0%}")
    for ej in (ejemplo("Banco mediano", 300_000, 0.03), ejemplo("Banco grande", 4_000_000, 0.02),
               ejemplo("Banco mediano prudente", 300_000, 0.03, "base", "prudente")):
        print(f"{ej['nombre']}: {ej['usuarios']} usuarios, {ej['factura']:,.0f} €/mes, {ej['anual']:,.0f} €/año, margen {ej['margen']:.0%}, valor {ej['valor']:,.0f}, neto banco {ej['neto_banco']:,.0f} €/mes")

    # comprobaciones
    assert factura_mensual(0) == CUOTA
    assert factura_mensual(25_000) == CUOTA + 25_000 * 2.20
    assert abs(factura_mensual(80_000) - (CUOTA + 25_000 * 2.20 + 55_000 * 1.95)) < 1e-6
    assert all(coste_usuario(ESCENARIOS_COSTE["base"]) < p for _, p in TRAMOS)
    print("comprobaciones OK")


# ---------- 5. Escenario a tres años del plan de negocio ----------
# (bancos, bancos nuevos, usuarios activos medios por banco). El piloto se descuenta de la implantación.
ESCENARIO_3_ANOS = [
    [2_000],                                  # año 1: un banco
    [6_000, 6_000, 6_000],                    # año 2: tres bancos medianos
    [60_000, 8_000, 8_000, 8_000, 8_000, 8_000],  # año 3: un banco grande y cinco medianos
]
NUEVOS = [1, 2, 3]


def ano(usuarios_por_banco, nuevos):
    ingresos = nuevos * IMPLANTACION + sum(12 * factura_mensual(u) for u in usuarios_por_banco)
    usuarios = sum(usuarios_por_banco)
    voz = usuarios * coste_usuario(ESCENARIOS_COSTE["base"]) * 12
    fijo = len(usuarios_por_banco) * FIJO_POR_BANCO * 12
    return dict(bancos=len(usuarios_por_banco), usuarios=usuarios, ingresos=ingresos, voz=voz, fijo=fijo,
                margen=ingresos - voz - fijo)


if __name__ == "__main__":
    for i, (b, n) in enumerate(zip(ESCENARIO_3_ANOS, NUEVOS), 1):
        a = ano(b, n)
        print(f"Año {i}: {a['bancos']} bancos, {a['usuarios']} usuarios, ingresos {a['ingresos']:,.0f}, voz {a['voz']:,.0f}, fijo {a['fijo']:,.0f}, margen {a['margen']:,.0f} ({a['margen'] / a['ingresos']:.0%})")
    assert ano([0], 1)["ingresos"] == IMPLANTACION + 12 * CUOTA
