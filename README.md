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

## Base de datos (Supabase)

Correr en el SQL Editor, en orden, un archivo por vez, todos los de `backend/sql` (del `01` en adelante). Todas las tablas quedan con RLS y sin policies: solo el backend (service role) lee y escribe. Cada usuario nuevo de Supabase Auth se copia solo a `public.usuarios` con el mismo id.

## Seguridad de la navegación sin login

- Lo público pasa solo por `/api/v1/publico/*`: muestra prestadores aprobados y campos públicos, con límite de 120 consultas por minuto por IP y paginado de 20.
- Las tablas siguen con RLS y sin policies; la función `buscar_prestadores_publicos` solo la puede ejecutar el backend.
- Login, registro y altas tienen su propio límite por IP. Las páginas que necesitan sesión mandan a `/ingresar` y vuelven solas.
- Netlify agrega cabeceras de seguridad (CSP, sin iframes, permisos de ubicación y cámara solo para el sitio). Si se suma un mapa o un script externo, hay que agregar su dominio en `netlify.toml`.

## Avisos

Email por Resend y WhatsApp por Twilio. Cómo crear las cuentas y configurarlo: `docs/AVISOS.md`.

## Supabase Auth

- Authentication → URL Configuration: Site URL `http://localhost:3000` (después la de Netlify) y en Redirect URLs `http://localhost:3000/auth/callback` (después también la de Netlify).
- Authentication → Providers → Google: Client ID y Secret de Google Cloud. En Google Cloud, el redirect URI autorizado es `https://<ref>.supabase.co/auth/v1/callback`.
- Para darse rol admin: primero `select id, email, rol from public.usuarios where email = '...'`, después `update public.usuarios set rol = 'admin' where email = '...'`.

## Render

- Root directory: `backend`
- Build command: `pip install -r requirements.txt`
- Start command: `cd app && uvicorn main:app --host 0.0.0.0 --port $PORT`
- Variables: las de `backend/.env.example`, con `ENTORNO=produccion` (apaga `/docs` y activa HSTS) y `FRONTEND_URL` con la URL de Netlify (se usa en los links de invitación y confirmación). `API_PUBLICA` con la URL pública del backend terminada en `/api/v1` (se usa en el link del calendario). `FRONTEND_ORIGINS` con la URL exacta de Netlify (y `http://localhost:3000`), separadas por coma; `NETLIFY_SITIO` con el nombre del sitio para aceptar los deploy previews.

## Publicar

Paso a paso para Render, Netlify y Supabase: `docs/PUBLICAR.md`.

## Netlify

Toma la configuración de `netlify.toml`. Variables: las de `frontend/nuxt/.env.example`, con `NUXT_PUBLIC_API_BASE` apuntando a Render.
