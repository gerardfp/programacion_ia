import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel

import negocio

mcp = FastMCP("Proveedor de Cerámicas Benigasló", stateless_http=True, json_response=True)
acciones = (negocio.cotizar_envio, negocio.enviar_mensaje, negocio.leer_conversacion,
            negocio.reservar_envio, negocio.seguimiento)
for accion in acciones:
    mcp.tool()(accion)
transporte = mcp.streamable_http_app()


@asynccontextmanager
async def lifespan(app):
    negocio.iniciar()
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="Proveedor de aula", lifespan=lifespan)
for accion in acciones:
    app.add_api_route("/api/" + accion.__name__, accion, methods=["POST"])


@app.exception_handler(ValueError)
async def error_dominio(request, exc):
    return JSONResponse({"detalle": str(exc)}, status_code=422)


@app.get("/")
def inicio():
    return FileResponse(Path(__file__).with_name("panel.html"))


class Respuesta(BaseModel):
    contacto: str
    texto: str


class Cambio(BaseModel):
    envio: int
    esperado: str


@app.post("/panel/responder")
def responder(entrada: Respuesta):
    return negocio.responder(entrada.contacto, entrada.texto)


@app.post("/panel/avanzar")
def avanzar(entrada: Cambio):
    return negocio.avanzar(entrada.envio, entrada.esperado)


@app.get("/eventos")
async def eventos(request: Request):
    async def emitir():
        anterior = None
        while not await request.is_disconnected():
            actual = json.dumps(await asyncio.to_thread(negocio.panel), ensure_ascii=False)
            if actual != anterior:
                yield "data: " + actual + "\n\n"
                anterior = actual
            else:
                yield ": conectado\n\n"
            await asyncio.sleep(0.65)
    return StreamingResponse(emitir(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


app.mount("/", transporte)
