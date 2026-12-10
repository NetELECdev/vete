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

## 2. Twilio (WhatsApp)

**Estado actual: en pausa.** Las cuentas de prueba (trial) nuevas de Twilio no pueden mandar plantillas de WhatsApp (error 20003 en la API de Content y 21654 "ContentSid Required" al enviar), y sin plantilla no se puede escribirle primero a nadie. Para activarlo hace falta pasar la cuenta a paga, registrar un número como remitente de WhatsApp Business y que Meta apruebe las plantillas en castellano.

Mientras tanto, en `backend\.env`:

        AVISOS_WHATSAPP=false

Con eso no se encolan avisos de WhatsApp ni se intentan mandar. El consentimiento y los celulares se siguen guardando, así que al activarlo funciona sin cambiar código.

Los pasos de abajo quedan para cuando se active.

1. Entrá a https://www.twilio.com/try-twilio y creá la cuenta (pide verificar email y celular).
2. En la página principal de la consola copiá **Account SID** y **Auth Token**.
3. Andá a **Messaging** → **Try it out** → **Send a WhatsApp message**. Ahí aparece el número del sandbox de tu cuenta (por ejemplo +1 737 250 8034 o +1 415 523 8886; usá el que te muestre a vos) y un código `join palabra-palabra`.
4. Desde tu WhatsApp mandale ese `join ...` al número del sandbox.
5. Con la cuenta de prueba (trial), Twilio solo manda a números verificados. Andá a **Phone Numbers** → **Manage** → **Verified Caller IDs** → **Add a new Caller ID**, cargá tu celular (+549…) y confirmá el código que te llega. Si no, el envío falla con el error 572002.
6. En `backend\.env`:

        TWILIO_ACCOUNT_SID=AC...
        TWILIO_AUTH_TOKEN=...
        TWILIO_WHATSAPP_DESDE=whatsapp:+17372508034
        AVISOS_REDIRIGIR_WHATSAPP=+549XXXXXXXXXX

   `TWILIO_WHATSAPP_DESDE` es el número del sandbox que te mostró Twilio, con `whatsapp:` adelante y sin espacios. `AVISOS_REDIRIGIR_WHATSAPP` es tu celular: en el sandbox solo te llegan mensajes a vos.

### Plantillas (ContentSid)

Las cuentas nuevas de Twilio no dejan mandar texto libre por WhatsApp: piden una plantilla (error 21654 "ContentSid Required").

1. En **Messaging** → **Try it out** → **Send a WhatsApp message**, mirá el ejemplo de código de la derecha. Ahí aparece un `ContentSid` que empieza con `HX` y un `ContentVariables` como `{"1":"12/1","2":"3pm"}`. Es la plantilla de prueba de recordatorio de turno ("Your appointment is coming up on {{1}} at {{2}}").
2. Copiá ese `HX...` y ponelo en `backend\.env`, todo en una línea y entre comillas simples:

        TWILIO_PLANTILLAS='{"default":{"sid":"HX...","variables":["fecha","hora"]}}'

   Cada número de la plantilla (`{{1}}`, `{{2}}`) toma, en orden, el dato que pongas en `variables`. Los datos disponibles son `nombre`, `mascota`, `negocio`, `fecha`, `hora`, `texto` (el aviso completo) y `asunto`.
3. Reiniciá uvicorn.

La plantilla de prueba está en inglés. Para producción se crean plantillas propias en castellano en **Messaging** → **Content Template Builder**, una por tipo de aviso, y Meta las aprueba. Ejemplo:

        TWILIO_PLANTILLAS='{"default":{"sid":"HX1","variables":["nombre","texto"]},"turno_recordatorio":{"sid":"HX2","variables":["nombre","mascota","negocio","fecha","hora"]}}'

Si `TWILIO_PLANTILLAS` queda vacío, se manda texto libre, que sirve en sandboxes viejos o dentro de las 24 h de una charla.

### El 9 de los celulares de Argentina

Vete guarda los celulares como `+549…`, que es el formato de WhatsApp. Si en tu cuenta de prueba verificaste el número sin el 9 (`+54…`), poné `AVISOS_REDIRIGIR_WHATSAPP` igual que como lo verificaste. Si con números reales Twilio rechaza el 9, `WHATSAPP_AR_SIN_9=true` lo saca al enviar.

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
