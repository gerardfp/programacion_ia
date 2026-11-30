from decimal import Decimal, ROUND_CEILING

ESCRITURAS = {"enviar_mensaje": "/enviar", "reservar_envio": "/reservar"}
LECTURAS = {"cotizar_envio", "leer_conversacion", "seguimiento"}


def autorizar(nombre, modo, rol):
    if nombre in ESCRITURAS and (rol != "comercial" or modo != ESCRITURAS[nombre]):
        raise ValueError("La sesión o la orden humana no autoriza esta acción.")


def presupuesto(producto, superficie):
    m2 = Decimal(str(superficie))
    if not m2.is_finite() or not 0 < m2 <= 10000:
        raise ValueError("Superficie fuera del intervalo (0, 10000].")
    cajas = int((m2 / producto["superficie_caja"]).to_integral_value(rounding=ROUND_CEILING))
    return {"referencia": producto["referencia"], "cajas": cajas,
            "peso_kg": cajas * producto["kg_caja"],
            "mercancia_centimos": cajas * producto["precio_centimos"],
            "existencias": producto["existencias"], "disponible": cajas <= producto["existencias"]}
