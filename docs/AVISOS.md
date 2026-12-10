# Avisos por email (Resend) y WhatsApp (Twilio)

Los avisos se guardan en la tabla `notificaciones` y un proceso los envía cuando llega su hora. Cada aviso sale por email y, si el tutor aceptó, también por WhatsApp.

## 1. Resend (email)

1. Entrá a https://resend.com y creá la cuenta con el email donde querés recibir las pruebas.
2. En **API Keys** → **Create API Key**, elegí permiso **Sending access** y copiá la clave (empieza con `re_`).
3. En `backend\.env`:

        RESEND_API_KEY=re_...
        AVISOS_EMAIL_REMITENTE=Vete <onboarding@resend.dev>
        AVISOS_REDIRIGIR_EMAIL=el-email-de-tu-cuenta-resend

   Sin dominio propio, Resend solo manda a la dirección de tu cuenta. `AVISOS_REDIRIGIR_EMAIL` hace que todos los mails de prueba te lleguen a vos.

Cuando tengas dominio: **Domains** → **Add Domain**, cargá los registros DNS que te muestra, cambiá el remitente a `Vete <avisos@tudominio>` y dejá vacío `AVISOS_REDIRIGIR_EMAIL`.

## 2. Twilio (WhatsApp, sandbox de prueba)

1. Entrá a https://www.twilio.com/try-twilio y creá la cuenta (pide verificar email y celular).
2. En la página principal de la consola copiá **Account SID** y **Auth Token**.
3. Andá a **Messaging** → **Try it out** → **Send a WhatsApp message**. Ahí aparece el número del sandbox de tu cuenta (por ejemplo +1 737 250 8034 o +1 415 523 8886; usá el que te muestre a vos) y un código `join palabra-palabra`.
4. Desde tu WhatsApp mandale ese `join ...` al número del sandbox.
5. En `backend\.env`:

        TWILIO_ACCOUNT_SID=AC...
        TWILIO_AUTH_TOKEN=...
        TWILIO_WHATSAPP_DESDE=whatsapp:+17372508034
        AVISOS_REDIRIGIR_WHATSAPP=+549XXXXXXXXXX

   `TWILIO_WHATSAPP_DESDE` es el número del sandbox que te mostró Twilio, con `whatsapp:` adelante y sin espacios. `AVISOS_REDIRIGIR_WHATSAPP` es tu celular: en el sandbox solo te llegan mensajes a vos.

Límites del sandbox: la unión dura 72 horas (después hay que mandar el `join` de nuevo) y los mensajes de texto libre llegan si escribiste al sandbox en las últimas 24 horas. Para probar, mandale "hola" antes.

Para producción hace falta un número propio registrado como remitente de WhatsApp Business y plantillas aprobadas por Meta para cada tipo de aviso. Eso se arma cuando haya dominio y datos del negocio.

## 3. Probar en tu compu

En `backend\.env` poné `AVISOS_AUTOMATICOS=true` y reiniciá uvicorn. Cada 60 segundos revisa la cola. Dá un turno a un paciente con email o con celular y WhatsApp aceptado, y en un minuto te llega la confirmación.

Para ver qué pasó con cada aviso, en el SQL Editor:

    select canal, estado, intentos, error, enviada_en from public.notificaciones order by creado_en desc limit 20;

## 4. Producción (Render + GitHub)

Render gratis se duerme, así que el envío lo dispara GitHub cada 10 minutos.

1. Generá un token: `py -c "import secrets; print(secrets.token_urlsafe(32))"`.
2. En Render agregá las mismas variables de Resend y Twilio, `TAREAS_TOKEN` con ese token y `AVISOS_AUTOMATICOS=false`.
3. En GitHub, en el repo: **Settings** → **Secrets and variables** → **Actions** → **New repository secret**:
   - `API_URL` = `https://<tu-backend>.onrender.com/api/v1`
   - `TAREAS_TOKEN` = el mismo token
4. En la pestaña **Actions** podés correr "Enviar avisos" a mano para probar.
