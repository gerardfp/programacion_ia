import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from unittest.mock import patch

import negocio as n
from control import autorizar, presupuesto


class Aula(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        parche = patch.dict(os.environ, {"PROVEEDOR_DB": carpeta.name + "/aula.db"})
        parche.start()
        self.addCleanup(parche.stop)
        n.iniciar()

    def test_presupuesto_de_marina(self):
        producto = dict(referencia="PAV-904-EXT", superficie_caja=Decimal("1.50"),
                        kg_caja=24, precio_centimos=2400, existencias=80)
        p = presupuesto(producto, 45)
        self.assertEqual((p["cajas"], p["peso_kg"], p["mercancia_centimos"]), (30, 720, 72000))
        self.assertEqual(presupuesto(producto, 45.01)["cajas"], 31)
        c = n.cotizar_envio("12001", p["peso_kg"])
        self.assertEqual(p["mercancia_centimos"] + c["centimos"], 76080)
        self.assertEqual(n.panel()["envios"], [])
        self.assertEqual(n.panel()["mensajes"], [])

    def test_sin_cobertura(self):
        with self.assertRaises(ValueError):
            n.cotizar_envio("28001", 720)
        self.assertEqual(n.panel()["cotizaciones"], [])

    def test_separacion_de_ordenes(self):
        for modo, rol in [("/enviar", "consulta"), ("/reservar", "comercial"), ("hola", "comercial")]:
            with self.assertRaises(ValueError):
                autorizar("enviar_mensaje", modo, rol)
        autorizar("enviar_mensaje", "/enviar", "comercial")

    def test_reintento_concurrente(self):
        with ThreadPoolExecutor(2) as pool:
            ids = list(pool.map(lambda _: n.enviar_mensaje("ana", "Hola", "m1"), range(2)))
        self.assertEqual(ids[0], ids[1])
        with self.assertRaises(ValueError):
            n.enviar_mensaje("pau", "Hola", "m1")
        n.responder("ana", "¿Y si recojo la mercancía?")
        self.assertEqual([m["sentido"] for m in n.leer_conversacion("ana")["mensajes"]], ["empresa", "cliente"])
        self.assertEqual(n.leer_conversacion("pau")["mensajes"], [])
        self.assertEqual(n.panel()["envios"], [])

    def test_reserva_y_seguimiento(self):
        cot = n.cotizar_envio("12001", 720)["id"]
        envio = n.reservar_envio(cot, "r1")["envio_id"]
        self.assertEqual(n.reservar_envio(cot, "r1")["envio_id"], envio)
        with self.assertRaises(ValueError):
            n.reservar_envio(cot, "otra")
        for estado in n.ESTADOS[:-1]:
            n.avanzar(envio, estado)
            with self.assertRaises(ValueError):
                n.avanzar(envio, estado)
        self.assertEqual([h["estado"] for h in n.seguimiento(envio)["historial"]], list(n.ESTADOS))

    def test_caducidad(self):
        cot = n.cotizar_envio("12001", 720)["id"]
        with patch.object(n, "ahora", return_value="2099-01-01"):
            with self.assertRaises(ValueError):
                n.reservar_envio(cot, "r1")
        self.assertEqual(n.panel()["envios"], [])


if __name__ == "__main__":
    unittest.main()
