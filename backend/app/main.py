import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from config import config
from starlette.concurrency import run_in_threadpool

from envio_avisos import enviar_pendientes
from routers import admin, adopciones, cuenta, hoy, archivos, asistente, carnet, lugares, memoriales, perdidas, calificaciones, campanas, contenidos, auth, calendario, cuidados, gastos, resenas, visitas, equipo, historia, mascotas, pacientes, caja, cupones, estadias, mensajes, paseos, pedidos, prestadores, productos, publico, reservas, salud, servicios, tareas, turnos

API = "/api/v1"

c = config()
es_prod = c.entorno == "produccion"

async def _bucle_avisos():
    while True:
        try:
            r = await run_in_threadpool(enviar_pendientes)
            if r["enviadas"] or r["reintento"] or r["error"]:
                logging.getLogger("uvicorn.error").info("Avisos: %s", r)
        except Exception:
            logging.getLogger("uvicorn.error").exception("Falló el envío automático de avisos")
        await asyncio.sleep(60)


@asynccontextmanager
async def ciclo_de_vida(_app):
    tarea = asyncio.create_task(_bucle_avisos()) if c.avisos_automaticos else None
    yield
    if tarea:
        tarea.cancel()


app = FastAPI(
    lifespan=ciclo_de_vida,
    title="Vete API",
    version=salud.VERSION,
    docs_url=None if es_prod else "/docs",
    redoc_url=None,
    openapi_url=None if es_prod else "/openapi.json",
)

log = logging.getLogger("uvicorn.error")


@app.middleware("http")
async def errores_con_cors(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as e:
        log.exception("Error no controlado en %s %s", request.method, request.url.path)
        detalle = "Error interno del servidor" if es_prod else f"Error interno: {type(e).__name__}: {e}"
        return JSONResponse({"detail": detalle}, status_code=500)


app.add_middleware(
    CORSMiddleware,
    allow_origins=c.origenes,
    allow_origin_regex=c.origen_regex,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    max_age=600,
)


@app.middleware("http")
async def cabeceras_seguridad(request: Request, call_next):
    respuesta = await call_next(request)
    h = respuesta.headers
    h.setdefault("X-Content-Type-Options", "nosniff")
    h.setdefault("X-Frame-Options", "DENY")
    h.setdefault("Referrer-Policy", "no-referrer")
    h.setdefault("Cross-Origin-Resource-Policy", "same-site")
    if es_prod:
        h.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if "authorization" in request.headers or not request.url.path.startswith(f"{API}/publico"):
        h["Cache-Control"] = "no-store"
    return respuesta


app.include_router(salud.router, prefix=API)
app.include_router(publico.router, prefix=API)
app.include_router(auth.router, prefix=API)
app.include_router(prestadores.router, prefix=API)
app.include_router(servicios.router, prefix=API)
app.include_router(equipo.router, prefix=API)
app.include_router(pacientes.router, prefix=API)
app.include_router(turnos.router, prefix=API)
app.include_router(tareas.router, prefix=API)
app.include_router(reservas.router, prefix=API)
app.include_router(historia.router, prefix=API)
app.include_router(mascotas.router, prefix=API)
app.include_router(archivos.router, prefix=API)
app.include_router(cuidados.router, prefix=API)
app.include_router(gastos.router, prefix=API)
app.include_router(calendario.router, prefix=API)
app.include_router(resenas.router, prefix=API)
app.include_router(visitas.router, prefix=API)
app.include_router(productos.router, prefix=API)
app.include_router(pedidos.router, prefix=API)
app.include_router(cupones.router, prefix=API)
app.include_router(caja.router, prefix=API)
app.include_router(estadias.router, prefix=API)
app.include_router(mensajes.router, prefix=API)
app.include_router(paseos.router, prefix=API)
app.include_router(adopciones.router, prefix=API)
app.include_router(calificaciones.router, prefix=API)
app.include_router(campanas.router, prefix=API)
app.include_router(contenidos.router, prefix=API)
app.include_router(asistente.router, prefix=API)
app.include_router(perdidas.router, prefix=API)
app.include_router(carnet.router, prefix=API)
app.include_router(lugares.router, prefix=API)
app.include_router(memoriales.router, prefix=API)
app.include_router(hoy.router, prefix=API)
app.include_router(admin.router, prefix=API)
app.include_router(cuenta.router, prefix=API)
