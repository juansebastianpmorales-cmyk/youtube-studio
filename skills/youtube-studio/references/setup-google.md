# Configurar el acceso a tu canal (una sola vez, ~15 min)

Hazlo con la cuenta de Google dueña del canal.

## 1. Crear el canal (si no lo tienes)
youtube.com → foto de perfil → **Crear un canal**.

## 2. Proyecto en Google Cloud
1. Entra a https://console.cloud.google.com/ y crea un proyecto (p. ej. `mi-canal-youtube`).
2. **APIs y servicios → Biblioteca**: activa **YouTube Data API v3** y **YouTube Analytics API**.

## 3. Pantalla de consentimiento OAuth
1. **APIs y servicios → Pantalla de consentimiento de OAuth** (o "Google Auth Platform").
2. Tipo de usuario: **Externo**. Nombre de la app, tu correo como contacto.
3. En **Usuarios de prueba** añade tu propio correo (el del canal).
4. Déjala en modo **Prueba**. Nota: en modo prueba la autorización caduca a los 7 días; para que
   dure, publica la app ("Publicar app") — para uso personal no requiere verificación completa,
   Google solo mostrará un aviso de "app no verificada" que puedes aceptar.

## 4. Credenciales
1. **APIs y servicios → Credenciales → Crear credenciales → ID de cliente de OAuth**.
2. Tipo: **TV y dispositivos de entrada limitada** (permite autorizar con un código, sin copiar
   secretos). Alternativa: **App de escritorio** (usa `auth --manual`).
3. Descarga el JSON y guárdalo como `~/.config/youtube-studio/client.json` (Claude te dirá cómo
   subirlo a la sesión; no lo pegues en el chat).

## 5. Autorizar
Claude ejecuta `yt_api.py auth` y te muestra una dirección (google.com/device) y un código.
Ábrela en tu móvil o PC, escribe el código y acepta. Listo.

## 6. (Opcional) Auditoría para publicar directo en público
Los vídeos subidos desde proyectos no auditados quedan privados. Puedes pedir la auditoría
gratuita: https://support.google.com/youtube/contact/yt_api_form — mientras tanto, cambia la
visibilidad a público desde YouTube Studio con un clic.

## Que la autorización sobreviva entre sesiones
El contenedor de Claude se borra al terminar. Opciones:
- Repetir el paso 5 al inicio de cada sesión (1 minuto).
- Guardar tú mismo, en la configuración del entorno de Claude Code, las variables
  `YT_CLIENT_ID`, `YT_CLIENT_SECRET` y `YT_REFRESH_TOKEN` (Claude te dice los valores a copiar
  del archivo local). Ten en cuenta que esas variables se guardan en texto plano en tu entorno.
