from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import config
from routers import auth, prestadores, salud

API = "/api/v1"

app = FastAPI(title="Vete API", version=salud.VERSION)

c = config()
app.add_middleware(
    CORSMiddleware,
    allow_origins=c.origenes,
    allow_origin_regex=c.origen_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(salud.router, prefix=API)
app.include_router(auth.router, prefix=API)
app.include_router(prestadores.router, prefix=API)
