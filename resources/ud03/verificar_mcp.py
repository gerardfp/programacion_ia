"""Prueba de integración en un proveedor levantado. Crea una cotización de aula."""
import asyncio
import json

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from cliente import URL_MCP


async def verificar():
    async with streamablehttp_client(URL_MCP) as (entrada, salida, _):
        async with ClientSession(entrada, salida) as sesion:
            await sesion.initialize()
            nombres = {t.name for t in (await sesion.list_tools()).tools}
            assert {"cotizar_envio", "enviar_mensaje", "reservar_envio", "seguimiento", "leer_conversacion"} <= nombres
            resultado = await sesion.call_tool("cotizar_envio", {"cp": "12001", "kg": 720})
            assert not resultado.isError
            cot = json.loads(resultado.content[0].text)
            assert cot["centimos"] == 4080
            async with httpx.AsyncClient() as http:
                async with http.stream("GET", URL_MCP.rsplit("/", 1)[0] + "/eventos") as flujo:
                    flujo.raise_for_status()
                    async for linea in flujo.aiter_lines():
                        if linea.startswith("data: "):
                            panel = json.loads(linea[6:])
                            assert cot in panel["cotizaciones"]
                            print(f"COT-{cot['id']} descubierta por MCP y visible en el panel.")
                            return
                    raise RuntimeError("El proveedor cerró el flujo sin enviar el panel.")


if __name__ == "__main__":
    asyncio.run(verificar())
