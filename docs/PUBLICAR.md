# Publicar Vete para probarla en el celular

Se publica gratis, sin dominio propio:

- Frontend en Netlify: `https://<nombre>.netlify.app`
- Backend en Render: `https://<nombre>.onrender.com`
- La base sigue en Supabase (VeteAr), la misma que usás en local.

Hace falta tener el repo subido a GitHub (el mismo donde hacés push).

## 1. Backend en Render

1. Entrá a https://render.com con tu cuenta de GitHub.
2. **New** → **Web Service** → elegí el repo de Vete.
3. Completá:
   - **Name**: `vete-api` (la URL queda `https://vete-api.onrender.com`; si está tomado, usá otro y anotalo).
   - **Region**: Oregon o Virginia (da igual).
   - **Root Directory**: `backend`
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `cd app && uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Instance Type**: Free
4. En **Environment Variables** cargá lo mismo que tenés en `backend\.env`, cambiando estas:

   | Variable | Valor |
   | --- | --- |
   | `PYTHON_VERSION` | `3.11.9` |
   | `ENTORNO` | `produccion` |
   | `FRONTEND_URL` | `https://<tu-sitio>.netlify.app` |
   | `FRONTEND_ORIGINS` | `https://<tu-sitio>.netlify.app,http://localhost:3000` |
   | `NETLIFY_SITIO` | `<tu-sitio>` |
   | `API_PUBLICA` | `https://vete-api.onrender.com/api/v1` |
   | `AVISOS_REDIRIGIR_EMAIL` | el email de tu cuenta de Resend |
   | `AVISOS_WHATSAPP` | `false` |

   Las claves (Supabase, Resend, Anthropic) van solo acá, nunca en el repo.
   Si todavía no sabés el nombre del sitio de Netlify, poné algo y lo corregís en el paso 3.
5. **Create Web Service**. Cuando termine, abrí `https://vete-api.onrender.com/api/v1/salud`: tiene que responder `{"estado":"ok"...}`.

El plan gratis se duerme después de 15 minutos sin uso. La primera consulta después de eso tarda unos 50 segundos; las siguientes son normales.

## 2. Frontend en Netlify

1. Entrá a https://app.netlify.com con tu cuenta de GitHub.
2. **Add new site** → **Import an existing project** → GitHub → el repo de Vete. Netlify lee `netlify.toml` solo (carpeta `frontend/nuxt`, comando y publicación).
3. Antes de publicar, en **Environment variables** agregá:

   | Variable | Valor |
   | --- | --- |
   | `NUXT_PUBLIC_API_BASE` | `https://vete-api.onrender.com/api/v1` |
   | `NUXT_PUBLIC_SUPABASE_URL` | la misma de tu `.env` del front |
   | `NUXT_PUBLIC_SUPABASE_ANON_KEY` | la misma de tu `.env` del front |

4. **Deploy**. Después, en **Site configuration** → **Change site name** podés ponerle un nombre (por ejemplo `vete-app`, queda `https://vete-app.netlify.app`).
5. Si cambiaste el nombre, volvé a Render y corregí `FRONTEND_URL`, `FRONTEND_ORIGINS` y `NETLIFY_SITIO` (Render se reinicia solo).

Cada push a GitHub vuelve a publicar los dos.

## 3. Supabase

**Authentication** → **URL Configuration**:

- **Site URL**: `https://<tu-sitio>.netlify.app`
- **Redirect URLs**: agregá `https://<tu-sitio>.netlify.app/auth/callback` y dejá la de localhost.

El ingreso con Google no necesita cambios en Google Cloud (pasa por Supabase).

## 4. Probar en el celular

Abrí `https://<tu-sitio>.netlify.app` en el celular. Para instalarla como app: en Chrome (Android) menú ⋮ → **Agregar a pantalla de inicio**; en Safari (iPhone) **Compartir** → **Agregar a inicio**.

## Qué pasa con los emails sin dominio propio

- **Avisos de Vete** (turnos, recordatorios, mensajes): Resend en modo prueba solo manda a tu propio email. Con `AVISOS_REDIRIGIR_EMAIL` todos te llegan a vos, aunque sean para otra cuenta. Sirve para probar, no para usuarios reales.
- **Confirmación de cuenta y recuperar contraseña**: los manda Supabase con su servidor de prueba, que tiene un límite bajo por hora y solo envía a los emails del equipo del proyecto. Para probar, usá tus cuentas actuales o entrá con Google.
- Cuando haya dominio: se verifica en Resend, se cambia el remitente, se vacía `AVISOS_REDIRIGIR_EMAIL` y se configura Resend como SMTP de Supabase (Authentication → Emails → SMTP Settings). Ver `docs/AVISOS.md`.

## Después de cada cambio en el backend

1. Hacé `git push`.
2. Abrí `https://vete-api-s9fy.onrender.com/api/v1/salud` y fijate que `version` sea la nueva.
3. Si sigue la versión anterior, en Render entrá al servicio y tocá **Manual Deploy → Deploy latest commit**. Para que no vuelva a pasar, revisá en **Settings → Build & Deploy** que **Auto-Deploy** esté en **On Commit**.
