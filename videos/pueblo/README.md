# En este pueblo — historias 3D

Trece historias originales en vertical (1080x1920, 30 fps), una por archivo de vídeo. Todas empiezan con "En este pueblo".

- `engine.js`: personajes, escenarios, luces, cámara y subtítulos (three.js).
- `stories.js`: guion, planos y efectos de cada historia (`silla`, `gigante`, `patos`, `sol`).
- `stories2.js`: segunda tanda (`sombra`, `gravedad`, `huevo`, `semaforo`), sin "Parte 2".
- `stories3.js`: tercera tanda (`gato`, `suenos`, `lunes`, `reves`, `boton`).
- `export.js`: saca el texto y los efectos a JSON. `page.js`: página que dibuja cada fotograma.
- `timeline.py`: voz (piper) y tiempos por palabra (whisper).
- `audio.py`: mezcla de voz, efectos y música original.
- `render.js`: fotogramas JPEG con Chromium. `metadata.md`: títulos y descripciones.

Orden: `esbuild export.js` → `node` → `timeline.py` → `audio.py` y `esbuild page.js` → `render.js` → `ffmpeg`.
La página necesita `font.ttf` (Montserrat variable) junto a `page.out.js`.
