import secrets

from fastapi import APIRouter, Header, HTTPException
from starlette.concurrency import run_in_threadpool

from config import config
from envio_avisos import enviar_pendientes

router = APIRouter(prefix="/tareas", tags=["tareas"], include_in_schema=False)


@router.post("/enviar-avisos")
async def enviar_avisos(x_tarea_token: str | None = Header(default=None)):
    esperado = config().tareas_token
    if not esperado or not x_tarea_token or not secrets.compare_digest(esperado, x_tarea_token):
        raise HTTPException(404, "Not Found")
    return await run_in_threadpool(enviar_pendientes)
