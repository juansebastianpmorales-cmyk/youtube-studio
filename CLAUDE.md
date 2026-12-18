# Instrucciones para Claude

## Al crear o rediseñar una página web

Siempre que se pida crear o rediseñar una página web o app web, aplica la skill
`web-legal-check` (`.claude/skills/web-legal-check/SKILL.md`): páginas legales,
consentimiento de cookies y formularios, accesibilidad, contenido honesto y
derechos de imágenes. Termina la respuesta con su apartado
"Revisión legal y de accesibilidad".

## Qué skills usar para cada tarea

Elige tú las skills según la tarea, aunque el usuario no las nombre. Carga primero
la principal y después las de apoyo que hagan falta; no cargues las que no aporten.

| Tarea | Principal | Apoyo |
|---|---|---|
| Página web, landing o portafolio nuevo | `taste-skill` | `impeccable`, `taste-copywriting`, `web-legal-check` (siempre) |
| Web completa grande, con varios agentes | `bunshin` | `impeccable`, `web-legal-check` |
| Rediseñar o revisar el aspecto de una web | `impeccable` | `paint`, `emil-design-eng` |
| Animaciones al hacer scroll, secciones fijas, paralaje | `gsap-scrolltrigger` | `lenis`, `gsap-timeline`, `choreograph` |
| Objeto 3D en una web | `cast` (módulo `threejs-r3f`) | `gsap-scrolltrigger`, `lenis` |
| Animar un componente o una interacción | `animate` | `emil-design-eng`, `gsap-core`, `interrupt-ui` |
| Varias cosas que se animan a la vez | `choreograph` | `gsap-timeline` |
| Arrastrar, deslizar, hojas inferiores | `gestures` | `apple-design` |
| Revisar o mejorar animaciones existentes | `review-animations` | `improve-animations`, `remove-animations`, `animation-performance` |
| Animaciones que van a tirones | `animation-performance` | `gsap-performance` |
| Contenido que salta al cargar | `fix-layout-shift` | |
| Web que debe sentirse nativa en el móvil | `mobile-native` | |
| Probar una interfaz con datos extremos | `break-ui` | |
| Investigar cómo lo hacen las mejores apps | `ui-research` | |
| Componentes animados de React Bits | `react-bits` (necesita acceso a reactbits.dev) | |
| GSAP en React / Vue / Svelte | `gsap-react` / `gsap-frameworks` | `gsap-core` |
| Textos de una web o app | `taste-copywriting` | |
| Crear, subir y gestionar vídeos del canal | `youtube-studio` | |
| Investigar vídeos o transcripciones de otros | `youtube` | |
| Vídeo explicativo animado | `explainer-video` | `motion-art-direction`, `animation-principles` |
| Infografía o datos animados | `animated-infographic` / `chart-animation` | `motion-art-direction` |
| Gráficos sobre un vídeo hablado (B-roll) | `talking-head-b-roll` | `lower-thirds` |
| Rótulos o títulos para OBS o el editor | `lower-thirds` | |
| Vídeo programado con React | `remotion-video` | `animation-principles` |
| Animación dibujada con código, sin imágenes | `javascript-animation` | `animation-principles` |
| App móvil con React Native / Expo | `animate-expo` | `gestures` |
| Código Swift (iPhone, Mac) | `write-swift` | `apple-design` |
