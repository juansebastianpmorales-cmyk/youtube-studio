---
name: web-legal-check
description: Checklist legal, de privacidad y de accesibilidad que se aplica a TODA página web o app web que se cree o rediseñe (landing, portafolio, tienda, web del canal, dashboard público). Úsala siempre al crear o publicar una web, junto con las skills de diseño y animación, para que el sitio no exponga al dueño a demandas o sanciones.
---

# Checklist legal y de accesibilidad para páginas web

Aplica esta lista a cada web que construyas. No es asesoría legal: prepara el sitio con buenas prácticas y señala lo que debe revisar un abogado.

## Regla de oro: no inventes datos legales

Nunca inventes el nombre de la empresa, la dirección, el NIF/RUT/NIT, el email legal, los precios ni los plazos. Si faltan, pregúntalos al usuario o deja marcadores claros como `[NOMBRE LEGAL DEL NEGOCIO]` y lístalos al final de tu respuesta.

## 1. Páginas legales (enlazadas en el pie de página)

- **Política de privacidad**: qué datos se recogen, para qué, base legal, cuánto tiempo se guardan, con quién se comparten, derechos del usuario y cómo ejercerlos.
- **Términos y condiciones**: uso del sitio, responsabilidad, propiedad intelectual, ley aplicable.
- **Política de cookies**: qué cookies se usan (propias y de terceros), para qué y cuánto duran.
- **Política de reembolsos / devoluciones**: solo si se vende algo (productos, cursos, suscripciones, membresías).
- **Datos del negocio / aviso legal**: titular, forma de contacto y datos de registro que exija la ley local.

## 2. Datos personales y consentimiento

- **Recoge solo los datos necesarios** en cada formulario; quita los campos que no hagan falta.
- **Consentimiento en formularios**: casilla sin marcar por defecto con enlace a la política de privacidad, y otra aparte si se van a enviar emails de marketing.
- **Banner de consentimiento de cookies**: comprueba si hace falta según dónde estén los visitantes (p. ej. UE/RGPD, Reino Unido, California, Brasil, Colombia). Si hace falta, las cookies no esenciales (analíticas, publicidad) no se cargan hasta que el usuario acepte, y rechazar debe ser tan fácil como aceptar.
- **Analíticas**: revisa qué herramienta se usa (Google Analytics, Plausible, etc.), si necesita consentimiento y si está declarada en la política de cookies.
- **Integraciones de terceros**: revisa cada script o embed externo (YouTube, mapas, chat, píxeles de anuncios, fuentes, pasarelas de pago), qué datos envía y declaralo. Usa modos con menos rastreo cuando existan (p. ej. `youtube-nocookie.com`).

## 3. Accesibilidad

- **Texto alternativo** (`alt`) descriptivo en todas las imágenes con contenido; `alt=""` en las decorativas.
- **Contraste de colores** que cumpla WCAG 2.2 AA (4.5:1 texto normal, 3:1 texto grande y elementos de interfaz). Compruébalo, no lo supongas.
- **Todo usable con teclado**: formularios, menús, modales y botones con orden de foco lógico y foco visible.
- **Etiquetas claras**: botones y enlaces que digan lo que hacen ("Enviar mensaje", no "Clic aquí"); cada campo con su `<label>`.
- Respeta `prefers-reduced-motion` en todas las animaciones (incluidas las de scroll con GSAP/Lenis).
- HTML semántico, idioma declarado (`<html lang="es">`) y títulos en orden.

## 4. Contenido honesto

- **Nada de reseñas ni testimonios falsos.** No inventes opiniones, clientes, logos de empresas ni cifras de usuarios. Si no hay reales, deja el hueco marcado o quita la sección.
- **Nada de afirmaciones sin respaldo**: quita "el mejor", "garantizado", "nº 1", resultados de salud o dinero, etc., si no hay prueba.
- **Derechos de las imágenes**: usa solo imágenes propias, generadas por ti o con licencia que permita ese uso (Unsplash, Pexels, CC0…), y anota la fuente. No uses logos ni marcas de otros sin permiso.

## 5. Ley local y riesgos

- Pregunta (o deduce del contexto) **en qué país opera el negocio y dónde están sus clientes**, y ajusta la lista a esas leyes (protección de datos, consumo, comercio electrónico, accesibilidad).
- Si el sitio vende a menores, trata datos de salud o financieros, o hace sorteos, avísalo como riesgo especial.

## Al terminar

Cierra tu respuesta con un apartado **"Revisión legal y de accesibilidad"** que diga:
1. Qué puntos de esta lista quedaron resueltos.
2. Qué marcadores o datos faltan por rellenar.
3. Qué riesgos detectaste y conviene que revise un abogado.
