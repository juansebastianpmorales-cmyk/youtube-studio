# Web de prueba: Escala Cósmica

Landing del canal con animaciones ligadas al scroll. Ábrela con un servidor local
(los módulos JavaScript no funcionan abriendo el archivo directamente):

```bash
cd web && python3 -m http.server 8000   # luego abre http://localhost:8000
```

## Qué usa
- **Three.js**: Sol 3D con superficie animada, la Tierra a escala real y la cámara que gira alrededor con el scroll.
- **GSAP ScrollTrigger + SplitText**: sección fija con 4 pasos, títulos que entran por líneas, tarjetas escalonadas, números que cuentan y planetas en scroll horizontal.
- **Lenis**: scroll suave, sincronizado con GSAP.
- Respeta "reducir movimiento" del sistema: todo se muestra fijo y legible.

## Pendiente antes de publicarla
Sustituir los marcadores entre corchetes: `[URL DEL CANAL]`, `[URL DEL VÍDEO]`,
`[NOMBRE LEGAL DEL TITULAR]`, `[NIF / RUT / NIT]`, `[EMAIL DE CONTACTO]`,
`[PROVEEDOR DE HOSTING]`, `[PAÍS]` y `[FECHA]`. "Escala Cósmica" es un nombre provisional.

## Licencias de `vendor/`
- GSAP 3.15.1 (gsap, ScrollTrigger, SplitText): GreenSock Standard "No Charge" License, https://gsap.com/standard-license
- Lenis 1.3.31: MIT, Darkroom Engineering
- Three.js 0.187.0: MIT, three.js authors
