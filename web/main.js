// Escala Cósmica: escena 3D (Three.js) + scroll suave (Lenis) + animaciones de scroll (GSAP ScrollTrigger, SplitText).
// Orden de cada fotograma, todo en el ticker de GSAP: 1) Lenis avanza el scroll, 2) se dibuja la escena 3D.
import * as THREE from './vendor/three.module.js';

const { gsap, ScrollTrigger, SplitText, Lenis } = window;
gsap.registerPlugin(ScrollTrigger, SplitText);

const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
document.documentElement.classList.toggle('js-motion', !reduceMotion);

/* ---------- Scroll suave: Lenis conducido por el ticker de GSAP ---------- */
const lenis = new Lenis({ autoRaf: false, anchors: { offset: -72 } });
lenis.on('scroll', ScrollTrigger.update);
gsap.ticker.add((time) => lenis.raf(time * 1000));
gsap.ticker.lagSmoothing(0);

/* ---------- Escena 3D ---------- */
const canvas = document.getElementById('scene');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: 'high-performance' });
renderer.setClearColor(0x05060a, 1);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(38, 1, 0.001, 2000);

// Estado que las animaciones de scroll modifican y el render lee.
const view = {
  sunX: 1.25,   // desplazamiento del Sol a la derecha en la portada
  dist: 4.6,    // distancia de la cámara
  theta: -0.5,  // giro alrededor del Sol (radianes)
  phi: 0.12,    // altura de la cámara (radianes)
  focus: 0,     // 0 = mira al Sol, 1 = mira a la Tierra
  earth: 0,     // visibilidad de la Tierra
  dim: 1,       // brillo general de la escena
  mark: 0,      // anillo que señala la Tierra
};

// Fondo de estrellas
{
  const n = 3000, pos = new Float32Array(n * 3), col = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    const u = Math.random() * 2 - 1, a = Math.random() * Math.PI * 2, r = 300 + Math.random() * 500;
    const s = Math.sqrt(1 - u * u);
    pos.set([r * s * Math.cos(a), r * u, r * s * Math.sin(a)], i * 3);
    const warm = Math.random();
    col.set([0.8 + warm * 0.2, 0.82 + warm * 0.1, 1 - warm * 0.25], i * 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  scene.add(new THREE.Points(g, new THREE.PointsMaterial({ size: 1.4, sizeAttenuation: false, vertexColors: true, transparent: true, opacity: 0.85, depthWrite: false })));
}

// El Sol: superficie con granulación animada y oscurecimiento del borde
const noise = /* glsl */`
  vec3 hash3(vec3 p){ p = vec3(dot(p,vec3(127.1,311.7,74.7)), dot(p,vec3(269.5,183.3,246.1)), dot(p,vec3(113.5,271.9,124.6))); return -1.0 + 2.0*fract(sin(p)*43758.5453123); }
  float noise(vec3 p){
    vec3 i = floor(p), f = fract(p), u = f*f*(3.0-2.0*f);
    return mix(mix(mix(dot(hash3(i+vec3(0,0,0)),f-vec3(0,0,0)), dot(hash3(i+vec3(1,0,0)),f-vec3(1,0,0)),u.x),
                   mix(dot(hash3(i+vec3(0,1,0)),f-vec3(0,1,0)), dot(hash3(i+vec3(1,1,0)),f-vec3(1,1,0)),u.x),u.y),
               mix(mix(dot(hash3(i+vec3(0,0,1)),f-vec3(0,0,1)), dot(hash3(i+vec3(1,0,1)),f-vec3(1,0,1)),u.x),
                   mix(dot(hash3(i+vec3(0,1,1)),f-vec3(0,1,1)), dot(hash3(i+vec3(1,1,1)),f-vec3(1,1,1)),u.x),u.y),u.z);
  }
  float fbm(vec3 p){ float v = 0.0, a = 0.5; for (int i = 0; i < 5; i++){ v += a*noise(p); p *= 2.03; a *= 0.5; } return v; }
`;
const sunUniforms = { uTime: { value: 0 }, uDim: { value: 1 } };
const sunGroup = new THREE.Group();
scene.add(sunGroup);
const sun = new THREE.Mesh(
  new THREE.SphereGeometry(1, 128, 128),
  new THREE.ShaderMaterial({
    uniforms: sunUniforms,
    vertexShader: /* glsl */`
      varying vec3 vPos; varying vec3 vNormal; varying vec3 vView;
      void main(){
        vPos = position;
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vNormal = normalize(mat3(modelMatrix) * normal);
        vView = normalize(cameraPosition - wp.xyz);
        gl_Position = projectionMatrix * viewMatrix * wp;
      }`,
    fragmentShader: /* glsl */`
      uniform float uTime; uniform float uDim;
      varying vec3 vPos; varying vec3 vNormal; varying vec3 vView;
      ${noise}
      void main(){
        float t = uTime * 0.04;
        float cells = fbm(vPos * 5.0 + vec3(t, -t, t * 0.5));
        float big = fbm(vPos * 1.6 - vec3(0.0, t * 0.6, 0.0));
        float h = clamp(0.55 + cells * 0.9 + big * 0.6, 0.0, 1.0);
        vec3 deep = vec3(0.70, 0.13, 0.0), mid = vec3(1.0, 0.45, 0.04), hot = vec3(1.0, 0.86, 0.45);
        vec3 col = mix(deep, mid, smoothstep(0.15, 0.6, h));
        col = mix(col, hot, smoothstep(0.6, 1.0, h));
        float mu = clamp(dot(vNormal, vView), 0.0, 1.0);
        col *= 0.42 + 0.58 * pow(mu, 0.45); // oscurecimiento del limbo
        gl_FragColor = vec4(col * 1.25 * uDim, 1.0);
      }`,
  })
);
sunGroup.add(sun);

// Halo (corona) aditivo
const halo = new THREE.Mesh(
  new THREE.SphereGeometry(1.6, 64, 64),
  new THREE.ShaderMaterial({
    uniforms: sunUniforms,
    transparent: true, depthWrite: false, side: THREE.BackSide, blending: THREE.AdditiveBlending,
    vertexShader: /* glsl */`
      varying vec3 vNormal; varying vec3 vView;
      void main(){
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vNormal = normalize(mat3(modelMatrix) * normal);
        vView = normalize(cameraPosition - wp.xyz);
        gl_Position = projectionMatrix * viewMatrix * wp;
      }`,
    fragmentShader: /* glsl */`
      uniform float uDim; varying vec3 vNormal; varying vec3 vView;
      void main(){
        float f = pow(clamp(dot(vNormal, -vView) - 0.18, 0.0, 1.0), 2.4);
        gl_FragColor = vec4(vec3(1.0, 0.55, 0.1) * f * 1.6 * uDim, f);
      }`,
  })
);
sunGroup.add(halo);

// La Tierra, a escala real respecto al Sol (radio 1/109)
const earthGroup = new THREE.Group();
earthGroup.position.set(1.55, 0.02, 0.35);
sunGroup.add(earthGroup);
const earthMat = new THREE.ShaderMaterial({
  uniforms: { uSunDir: { value: new THREE.Vector3() }, uAlpha: { value: 0 } },
  transparent: true,
  vertexShader: /* glsl */`
    varying vec3 vNormal; varying vec3 vPos;
    void main(){ vNormal = normalize(mat3(modelMatrix) * normal); vPos = position; gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position, 1.0); }`,
  fragmentShader: /* glsl */`
    uniform vec3 uSunDir; uniform float uAlpha; varying vec3 vNormal; varying vec3 vPos;
    void main(){
      float land = step(0.25, sin(vPos.x * 900.0) * sin(vPos.y * 700.0 + 1.3) + sin(vPos.z * 500.0));
      vec3 col = mix(vec3(0.1, 0.38, 0.85), vec3(0.2, 0.55, 0.25), land * 0.7);
      float l = clamp(dot(vNormal, uSunDir), 0.0, 1.0);
      gl_FragColor = vec4(col * (0.08 + 1.1 * l), uAlpha);
    }`,
});
const earth = new THREE.Mesh(new THREE.SphereGeometry(1 / 109, 48, 48), earthMat);
earthGroup.add(earth);
// Marcador para encontrar la Tierra desde lejos
const marker = new THREE.Mesh(
  new THREE.RingGeometry(0.055, 0.062, 64),
  new THREE.MeshBasicMaterial({ color: 0x3fa7ff, transparent: true, opacity: 0, depthWrite: false })
);
earthGroup.add(marker);

// Cámara y render
const target = new THREE.Vector3();
const tmp = new THREE.Vector3();
function resize() {
  const w = window.innerWidth, h = window.innerHeight;
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  // En móvil (vertical) el Sol se aleja un poco para que quepa
  camera.userData.fit = w < h ? 1.45 : 1;
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);
resize();

const timer = new THREE.Timer();
function render() {
  timer.update();
  const dt = Math.min(timer.getDelta(), 0.05);
  if (!reduceMotion) {
    sunUniforms.uTime.value += dt;
    sun.rotation.y += dt * 0.03;
  }
  sunGroup.position.x = view.sunX * (camera.userData.fit > 1 ? 0.35 : 1);
  sunUniforms.uDim.value = view.dim;

  // A dónde mira la cámara: del Sol a la Tierra según "focus"
  earthGroup.getWorldPosition(tmp);
  target.copy(sunGroup.position).lerp(tmp, view.focus);

  const d = view.dist * camera.userData.fit;
  camera.position.set(
    target.x + d * Math.cos(view.phi) * Math.sin(view.theta),
    target.y + d * Math.sin(view.phi),
    target.z + d * Math.cos(view.phi) * Math.cos(view.theta)
  );
  camera.lookAt(target);

  earthMat.uniforms.uAlpha.value = view.earth;
  earthMat.uniforms.uSunDir.value.copy(sunGroup.position).sub(tmp).normalize();
  marker.material.opacity = view.mark * 0.9 * (1 - view.focus) ** 3;
  marker.lookAt(camera.position);

  renderer.render(scene, camera);
}
gsap.ticker.add(render); // se añade después de Lenis: dibuja con el scroll ya actualizado

/* ---------- Texto que entra por líneas (SplitText) ---------- */
function splitReveal(el, vars = {}) {
  const split = SplitText.create(el, { type: 'lines,words', mask: 'lines', autoSplit: true,
    onSplit: (self) => gsap.from(self.words, {
      yPercent: 110, duration: 0.9, ease: 'expo.out', stagger: 0.04, ...vars,
    }),
  });
  return split;
}

/* ---------- Números que cuentan hasta su valor ---------- */
const fmt = (v, dec, group) => v.toLocaleString('es-ES', { minimumFractionDigits: dec, maximumFractionDigits: dec, useGrouping: group ? 'always' : false });
function countUp(el) {
  const end = parseFloat(el.dataset.count), dec = +(el.dataset.decimals || 0), group = el.hasAttribute('data-group');
  const o = { v: 0 };
  gsap.to(o, { v: end, duration: 1.6, ease: 'power3.out', onUpdate: () => { el.textContent = fmt(o.v, dec, group); } });
}

/* ---------- Coreografía del scroll ---------- */
const steps = [...document.querySelectorAll('.step')];
let current = 0;
function showStep(i) {
  if (i === current) return;
  const prev = steps[current], next = steps[i];
  const dir = i > current ? 1 : -1;
  current = i;
  gsap.to(prev, { opacity: 0, y: -24 * dir, duration: 0.35, ease: 'power2.in', overwrite: true, onComplete: () => prev.classList.remove('is-active') });
  next.classList.add('is-active');
  gsap.fromTo(next, { opacity: 0, y: 24 * dir }, { opacity: 1, y: 0, duration: 0.6, delay: 0.15, ease: 'power3.out', overwrite: true });
  if (i === 2) next.querySelectorAll('[data-count]').forEach(countUp);
}

if (reduceMotion) {
  // Vista fija y legible: el Sol a un lado y la Tierra visible
  Object.assign(view, { sunX: 1.25, dist: 4.6, theta: -0.5, phi: 0.12, earth: 1, mark: 1, dim: 0.9 });
} else {
  // Portada: los títulos entran
  gsap.from('.hero .kicker, .hero-sub, .hero-cta, .scroll-hint', { opacity: 0, y: 16, duration: 0.8, ease: 'power3.out', stagger: 0.08, delay: 0.35 });
  splitReveal(document.querySelector('.hero-title'), { delay: 0.1 });
  gsap.from(view, { dist: 9, dim: 0, duration: 2.2, ease: 'expo.out' });

  // Portada -> sección fija: el Sol se centra y se acerca
  gsap.timeline({ scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: 1 } })
    .to(view, { sunX: 0, dist: 3.4, theta: 0, ease: 'none' }, 0)
    .to('.hero > *', { opacity: 0, y: -40, stagger: 0.03, ease: 'none' }, 0);

  // Sección fija (sticky): la cámara viaja a la Tierra y luego da la vuelta completa al Sol
  gsap.timeline({
    scrollTrigger: {
      trigger: '.scale', start: 'top top', end: 'bottom bottom', scrub: 1,
      onUpdate: (self) => showStep(Math.min(steps.length - 1, Math.floor(self.progress * steps.length * 0.999))),
    },
  })
    .to('.progress span', { scaleY: 1, ease: 'none', duration: 4 }, 0)
    .to(view, { theta: 0.5, phi: 0.25, duration: 1, ease: 'none' }, 0)
    // 02: aparece la Tierra y la cámara se acerca a ella; el Sol llena el fondo
    .to(view, { earth: 1, mark: 1, duration: 0.3, ease: 'none' }, 0.8)
    // vista lateral: la Tierra medio iluminada con el borde del Sol detrás
    .to(view, { focus: 1, dist: 0.09, theta: -0.25, phi: 0.06, duration: 1, ease: 'power2.inOut' }, 1)
    // 03: nos alejamos de nuevo
    .to(view, { focus: 0, dist: 3.9, theta: 2.2, phi: 0.35, duration: 1, ease: 'power2.inOut' }, 2)
    .to(view, { mark: 0, duration: 0.4, ease: 'none' }, 2.6)
    // 04: vuelta completa: el Sol visto desde todos los lados, incluso desde arriba
    .to(view, { theta: 2.2 + Math.PI * 2, duration: 1, ease: 'none' }, 3)
    .to(view, { phi: 1.15, duration: 0.5, ease: 'sine.inOut', yoyo: true, repeat: 1 }, 3);

  // Datos: el Sol se aparta y se atenúa para que el texto se lea bien
  gsap.timeline({ scrollTrigger: { trigger: '.facts', start: 'top bottom', end: 'top 20%', scrub: 1 } })
    .to(view, { sunX: -2.4, dist: 5.4, phi: 0.2, dim: 0.35, ease: 'none' }, 0);
  gsap.timeline({ scrollTrigger: { trigger: '.system', start: 'top bottom', endTrigger: '.outro', end: 'center center', scrub: 1 } })
    .to(view, { sunX: 0, dist: 18, theta: '+=1.2', dim: 0.12, ease: 'none' }, 0);

  document.querySelectorAll('.section-head h2[data-split], .outro h2[data-split]').forEach((h) => {
    SplitText.create(h, { type: 'lines,words', mask: 'lines', autoSplit: true,
      onSplit: (self) => gsap.from(self.words, { yPercent: 110, duration: 0.9, ease: 'expo.out', stagger: 0.03,
        scrollTrigger: { trigger: h, start: 'top 85%', once: true } }),
    });
  });

  // Tarjetas: entran escalonadas y sus números cuentan
  gsap.set('.card', { opacity: 0, y: 40 });
  ScrollTrigger.batch('.card', {
    start: 'top 88%', once: true,
    onEnter: (els) => {
      gsap.to(els, { opacity: 1, y: 0, duration: 0.8, ease: 'power3.out', stagger: 0.08 });
      els.forEach((c) => c.querySelectorAll('[data-count]').forEach(countUp));
    },
  });

  // Sistema solar: scroll vertical que mueve los planetas en horizontal
  const track = document.querySelector('.track');
  const distance = () => Math.max(0, track.scrollWidth - window.innerWidth);
  const horizontal = gsap.to(track, {
    x: () => -distance(), ease: 'none',
    scrollTrigger: { trigger: '.system-pin', pin: true, start: 'top top', end: () => '+=' + distance(), scrub: 1, invalidateOnRefresh: true },
  });
  gsap.utils.toArray('.planet').forEach((p) => {
    gsap.from(p.querySelector('.ball'), { scale: 0, rotate: -90, duration: 0.9, ease: 'back.out(1.6)',
      scrollTrigger: { trigger: p, containerAnimation: horizontal, start: 'left 92%', toggleActions: 'play none none reverse' } });
  });

  // Último vídeo y cierre
  gsap.from('.video-card > *', { opacity: 0, y: 40, duration: 0.9, ease: 'power3.out', stagger: 0.12,
    scrollTrigger: { trigger: '.video-card', start: 'top 80%', once: true } });
  gsap.from('.outro p, .outro .btn', { opacity: 0, y: 24, duration: 0.8, ease: 'power3.out', stagger: 0.1,
    scrollTrigger: { trigger: '.outro', start: 'top 70%', once: true } });
}

// Recalcular posiciones cuando todo haya cargado
window.addEventListener('load', () => ScrollTrigger.refresh());
