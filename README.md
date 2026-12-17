# youtube-studio

Skills de Claude para investigar YouTube y gestionar tu propio canal.

| Skill | Qué hace |
|---|---|
| `youtube` | Transcripciones, datos de vídeos, búsquedas, vídeos de canales y playlists (sin clave). |
| `youtube-studio` | Crea vídeos narrados y miniaturas, los sube y programa, edita metadatos, gestiona playlists, lee/responde/modera comentarios y muestra estadísticas. |

## Instalar
```bash
./install.sh          # copia las skills a ~/.claude/skills e instala dependencias
```
Requiere acceso de red a `www.youtube.com` (skill `youtube`), `*.googleapis.com` (API) y,
opcionalmente, `huggingface.co` (voz natural en español).

## Configurar el acceso a tu canal
Sigue [skills/youtube-studio/references/setup-google.md](skills/youtube-studio/references/setup-google.md).

## Probar el generador de vídeos
```bash
python3 skills/youtube-studio/scripts/make_video.py render examples/demo.json -o demo.mp4
```
