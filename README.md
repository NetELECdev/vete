# Vete

App para coordinar veterinarias, mascotas, dueños y servicios. Primera versión: lado clínica.

## Estructura

- `frontend/nuxt`: Nuxt 3 estático (SSG) + Pinia + PWA. Se publica en Netlify.
- `backend`: FastAPI. Se publica en Render.
- `backend/sql`: scripts para el SQL Editor de Supabase.

## Correr local (PowerShell)

Backend, en una terminal:

    cd C:\dev\vete\backend
    py -3.11 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    Copy-Item .env.example .env
    cd app
    uvicorn main:app --reload --port 8000

Frontend, en otra terminal:

    cd C:\dev\vete\frontend\nuxt
    npm install
    Copy-Item .env.example .env
    npm run dev

Abrir http://localhost:3000/intro. Tiene que decir "Conectado · API 0.1.0".

## Render

- Root directory: `backend`
- Build command: `pip install -r requirements.txt`
- Start command: `cd app && uvicorn main:app --host 0.0.0.0 --port $PORT`
- Variables: las de `backend/.env.example`. `FRONTEND_ORIGINS` con la URL exacta de Netlify (y `http://localhost:3000`), separadas por coma; `NETLIFY_SITIO` con el nombre del sitio para aceptar los deploy previews.

## Netlify

Toma la configuración de `netlify.toml`. Variables: las de `frontend/nuxt/.env.example`, con `NUXT_PUBLIC_API_BASE` apuntando a Render.
