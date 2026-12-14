from fastapi import APIRouter

router = APIRouter(tags=["salud"])

VERSION = "0.31.0"


@router.get("/salud")
def salud():
    return {"estado": "ok", "version": VERSION}
