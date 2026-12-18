/* Motor de animaciones: Lenis + GSAP ScrollTrigger + escena 3D Three.js */
(() => {
  const C = window.SITE;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const mobile = matchMedia('(max-width: 860px)').matches;
  const css = getComputedStyle(document.documentElement);
  const col = n => css.getPropertyValue(n).trim();

  /* ---------- smooth scroll ---------- */
  let lenis = null;
  if (!reduce) {
    lenis = new Lenis({ lerp: 0.085, wheelMultiplier: 1 });
    lenis.on('scroll', ScrollTrigger.update);
    gsap.ticker.add(t => lenis.raf(t * 1000));
    gsap.ticker.lagSmoothing(0);
  }
  document.querySelectorAll('a[href^="#"]').forEach(a => a.addEventListener('click', e => {
    const id = a.getAttribute('href');
    if (id.length < 2) return;
    e.preventDefault();
    lenis ? lenis.scrollTo(id, { offset: -60, duration: 1.6 }) : document.querySelector(id).scrollIntoView({ behavior: 'smooth' });
  }));

  /* ---------- split text ---------- */
  const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  document.querySelectorAll('[data-split]').forEach(el => {
    el.innerHTML = el.textContent.trim().split(/\s+/).map(w =>
      `<span class="w"><span class="wi">${[...w].map(c => `<span class="ch">${esc(c)}</span>`).join('')}</span></span>`).join(' ');
  });

  /* ---------- nav / progress ---------- */
  const nav = document.querySelector('nav');
  let lastY = 0;
  ScrollTrigger.create({
    start: 0, end: 'max',
    onUpdate: s => {
      const y = s.scroll();
      nav.classList.toggle('scrolled', y > 40);
      nav.classList.toggle('hide', y > lastY && y > 500);
      lastY = y;
      gsap.set('.progress', { scaleX: s.progress });
    }
  });

  /* ---------- cursor + magnetic ---------- */
  const cur = document.querySelector('.cursor');
  if (cur && matchMedia('(hover:hover)').matches) {
    const qx = gsap.quickTo(cur, 'x', { duration: .25, ease: 'power3' }), qy = gsap.quickTo(cur, 'y', { duration: .25, ease: 'power3' });
    addEventListener('mousemove', e => { qx(e.clientX); qy(e.clientY); });
    document.querySelectorAll('a,button,.rcard,figure').forEach(el => {
      el.addEventListener('mouseenter', () => cur.classList.add('big'));
      el.addEventListener('mouseleave', () => cur.classList.remove('big'));
    });
    document.querySelectorAll('.btn').forEach(b => {
      b.addEventListener('mousemove', e => {
        const r = b.getBoundingClientRect();
        gsap.to(b, { x: (e.clientX - r.left - r.width / 2) * .3, y: (e.clientY - r.top - r.height / 2) * .4, duration: .4 });
      });
      b.addEventListener('mouseleave', () => gsap.to(b, { x: 0, y: 0, duration: .6, ease: 'elastic.out(1,.4)' }));
    });
  }

  /* ---------- 3D scene ---------- */
  const scroll3d = { p: 0 };
  const scene3d = buildScene();

  /* ---------- intro ---------- */
  const intro = gsap.timeline({ paused: true });
  intro.to('#loader .bar i', { width: '100%', duration: 1.1, ease: 'power2.inOut' })
    .to('#loader .ln span', { yPercent: -110, duration: .6, ease: 'power3.in' }, '+=.1')
    .to('#loader', { yPercent: -100, duration: 1, ease: 'expo.inOut' }, '-=.2')
    .from('.hero h1 .ch', { yPercent: 115, rotateX: -80, opacity: 0, duration: 1.1, ease: 'expo.out', stagger: .035 }, '-=.55')
    .from('.hero .eyebrow, .hero .lead, .hero .ctas, .hero .rating, .scroll-hint', { y: 40, opacity: 0, duration: 1, ease: 'power3.out', stagger: .1 }, '-=.8')
    .from(scene3d ? scene3d.group.scale : {}, { x: 0.001, y: 0.001, z: 0.001, duration: 1.6, ease: 'elastic.out(1,.55)' }, '-=1.3')
    .from('nav', { yPercent: -100, opacity: 0, duration: .8 }, '-=1');
  const pct = document.querySelector('#loader .pct');
  gsap.to({ v: 0 }, { v: 100, duration: 1.1, ease: 'power2.inOut', onUpdate() { pct.textContent = Math.round(this.targets()[0].v) + '%'; } });
  const go = () => intro.play();
  document.readyState === 'complete' ? setTimeout(go, 150) : addEventListener('load', go);
  setTimeout(go, 3500); // por si alguna imagen tarda

  /* ---------- hero photos ---------- */
  const hps = document.querySelector('.hero-photos');
  if (hps) {
    intro.from('.hero-photos .hp, .hero-photos .sticker', { y: 160, rotate: 0, opacity: 0, duration: 1.3, ease: 'expo.out', stagger: .12 }, 2.1);
    gsap.to('.hero-photos .sticker', { rotate: -4, y: -10, duration: 2.4, ease: 'sine.inOut', yoyo: true, repeat: -1 });
    gsap.to('.hero-photos .hp.a', { yPercent: -18, rotate: -12, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } });
    gsap.to('.hero-photos .hp.b', { yPercent: -40, rotate: 18, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } });
    if (matchMedia('(hover:hover)').matches) addEventListener('pointermove', e => {
      const x = e.clientX / innerWidth - .5, y = e.clientY / innerHeight - .5;
      gsap.to(hps, { rotateY: x * 14, rotateX: -y * 12, duration: .8, transformPerspective: 1000 });
    });
  }

  /* ---------- hero scroll ---------- */
  gsap.to(scroll3d, { p: 1, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } });
  gsap.to('.hero-inner', { yPercent: 35, opacity: 0, ease: 'none', scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true } });

  /* ---------- marquee speed skew ---------- */
  const mq = document.querySelector('.marquee .track');
  if (mq) ScrollTrigger.create({ onUpdate: s => gsap.to(mq, { skewX: gsap.utils.clamp(-12, 12, s.getVelocity() / -200), duration: .4 }) });

  /* ---------- reveals ---------- */
  ScrollTrigger.batch('[data-r]', {
    start: 'top 88%',
    onEnter: b => gsap.to(b, { opacity: 1, y: 0, duration: 1.1, ease: 'power3.out', stagger: .09, overwrite: true })
  });
  document.querySelectorAll('h2[data-split]').forEach(h => {
    gsap.from(h.querySelectorAll('.ch'), { yPercent: 110, opacity: 0, rotate: 8, duration: .9, ease: 'expo.out', stagger: .018,
      scrollTrigger: { trigger: h, start: 'top 85%' } });
  });

  /* about image */
  const pic = document.querySelector('.about .pic');
  if (pic) {
    gsap.to(pic, { clipPath: 'inset(0% 0% 0% 0% round 28px)', ease: 'none', scrollTrigger: { trigger: pic, start: 'top 90%', end: 'center 55%', scrub: 1 } });
    gsap.to(pic.querySelector('img'), { scale: 1, yPercent: 6, ease: 'none', scrollTrigger: { trigger: pic, start: 'top bottom', end: 'bottom top', scrub: true } });
  }
  /* counters */
  document.querySelectorAll('[data-count]').forEach(el => {
    const to = parseFloat(el.dataset.count), dec = (el.dataset.count.split('.')[1] || '').length;
    const o = { v: 0 };
    gsap.to(o, { v: to, duration: 2, ease: 'power2.out', scrollTrigger: { trigger: el, start: 'top 90%' },
      onUpdate: () => el.textContent = o.v.toFixed(dec).replace('.', ',') + (el.dataset.suffix || '') });
  });

  /* horizontal recommended */
  const track = document.querySelector('.recs .track');
  if (track && !mobile) {
    const dist = () => track.scrollWidth - innerWidth;
    const tw = gsap.to(track, { x: () => -dist(), ease: 'none',
      scrollTrigger: { trigger: '.recs', pin: '.recs .pin', start: 'top top', end: () => '+=' + dist(), scrub: 1, invalidateOnRefresh: true } });
    track.querySelectorAll('.rcard').forEach(c => {
      gsap.fromTo(c, { rotateY: -32, z: -120, opacity: .5 }, { rotateY: 0, z: 0, opacity: 1, ease: 'none',
        scrollTrigger: { trigger: c, containerAnimation: tw, start: 'left 100%', end: 'left 45%', scrub: true } });
      const im = c.querySelector('img');
      if (im) gsap.fromTo(im, { xPercent: -8 }, { xPercent: 8, ease: 'none', scrollTrigger: { trigger: c, containerAnimation: tw, start: 'left right', end: 'right left', scrub: true } });
    });
  }
  /* tilt on hover */
  document.querySelectorAll('[data-tilt]').forEach(el => {
    el.addEventListener('mousemove', e => {
      const r = el.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
      gsap.to(el, { rotateY: x * 14, rotateX: -y * 14, transformPerspective: 900, duration: .5 });
    });
    el.addEventListener('mouseleave', () => gsap.to(el, { rotateX: 0, rotateY: 0, duration: .8, ease: 'power3.out' }));
  });

  /* experience zoom */
  const fr = document.querySelector('.exp .frame');
  if (fr) {
    const tl = gsap.timeline({ scrollTrigger: { trigger: '.exp', start: 'top top', end: 'bottom bottom', scrub: 1 } });
    tl.to(fr, { width: '100vw', height: '100vh', borderRadius: 0, ease: 'power2.inOut' })
      .to(fr.querySelector('img'), { scale: 1, ease: 'none' }, 0)
      .from('.exp .txt > *', { y: 80, opacity: 0, stagger: .15 }, .35);
  }

  /* menu tabs */
  const tabs = document.querySelectorAll('.tabs button'), lists = document.querySelectorAll('.mlist');
  tabs.forEach((b, i) => b.addEventListener('click', () => {
    tabs.forEach(t => t.classList.remove('on')); b.classList.add('on');
    lists.forEach((l, j) => l.hidden = j !== i);
    gsap.fromTo(lists[i].children, { y: 30, opacity: 0 }, { y: 0, opacity: 1, duration: .6, stagger: .06, ease: 'power3.out' });
    ScrollTrigger.refresh();
  }));
  lists.forEach((l, j) => l.hidden = j !== 0);

  /* 3D gallery */
  const grid = document.querySelector('.gal .grid');
  if (grid) {
    gsap.fromTo(grid, { rotateX: 48, rotateZ: -14, scale: .78, y: 80 }, { rotateX: 0, rotateZ: 0, scale: 1, y: 0, ease: 'none',
      scrollTrigger: { trigger: '.gal .stage', start: 'top bottom', end: 'center center', scrub: 1 } });
    grid.querySelectorAll('figure img').forEach(im => gsap.fromTo(im, { scale: 1.3 }, { scale: 1, ease: 'none',
      scrollTrigger: { trigger: im, start: 'top bottom', end: 'bottom top', scrub: true } }));
  }
  /* footer */
  gsap.from('footer .huge', { xPercent: 20, ease: 'none', scrollTrigger: { trigger: 'footer', start: 'top bottom', end: 'bottom bottom', scrub: true } });

  /* =========================================================== */
  function buildScene() {
    const canvas = document.getElementById('gl');
    if (!canvas || !window.THREE) return null;
    let renderer;
    try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true }); } catch (e) { return null; }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.05;
    const scene = new THREE.Scene();
    const pmrem = new THREE.PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    const cam = new THREE.PerspectiveCamera(35, 1, .1, 100);
    cam.position.set(0, .4, 7.2);

    const key = new THREE.DirectionalLight(0xffffff, 2.2); key.position.set(3, 5, 4); scene.add(key);
    const rim = new THREE.PointLight(new THREE.Color(col('--accent')), 30, 20); rim.position.set(-3, 1.5, -2); scene.add(rim);
    scene.add(new THREE.HemisphereLight(0xffffff, new THREE.Color(col('--glow')), .6));

    const group = new THREE.Group(); scene.add(group);
    const hero = new THREE.Group(); group.add(hero);
    const floaters = [];
    const C1 = new THREE.Color(col('--obj')), C2 = new THREE.Color(col('--obj2')), ACC = new THREE.Color(col('--accent'));
    const V = (x, y) => new THREE.Vector2(x, y);
    const phys = (color, o = {}) => new THREE.MeshPhysicalMaterial(Object.assign({ color, roughness: .3, metalness: 0, clearcoat: 1, clearcoatRoughness: .15 }, o));

    // textura de arte latte / superficie
    function surfaceTex(type) {
      const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d');
      if (type === 'latte' || type === 'dark') {
        g.fillStyle = type === 'dark' ? '#1a0f08' : '#7a4a2a'; g.fillRect(0, 0, 512, 512);
        const rg = g.createRadialGradient(256, 256, 20, 256, 256, 256); rg.addColorStop(0, type === 'dark' ? '#2a1a10' : '#a06a40'); rg.addColorStop(1, 'rgba(0,0,0,0)');
        g.fillStyle = rg; g.fillRect(0, 0, 512, 512);
        g.fillStyle = type === 'dark' ? '#e9b949' : '#f6e6d2';
        g.beginPath(); g.moveTo(256, 380); g.bezierCurveTo(90, 270, 120, 120, 256, 190); g.bezierCurveTo(392, 120, 422, 270, 256, 380); g.fill();
        g.strokeStyle = type === 'dark' ? '#1a0f08' : '#7a4a2a'; g.lineWidth = 7;
        for (let i = 0; i < 4; i++) { g.beginPath(); g.arc(256, 205 + i * 40, 60 - i * 12, Math.PI * .15, Math.PI * .85); g.stroke(); }
      } else if (type === 'mole') {
        g.fillStyle = '#4a1d10'; g.fillRect(0, 0, 512, 512);
        for (let i = 0; i < 140; i++) { g.fillStyle = 'rgba(255,240,210,.9)'; g.beginPath(); g.ellipse(Math.random() * 512, Math.random() * 512, 5, 3, Math.random() * 3, 0, 7); g.fill(); }
      } else if (type === 'cocktail') {
        const lg = g.createLinearGradient(0, 0, 512, 512); lg.addColorStop(0, '#ff6a45'); lg.addColorStop(1, '#c8321c'); g.fillStyle = lg; g.fillRect(0, 0, 512, 512);
        for (let i = 0; i < 40; i++) { g.fillStyle = 'rgba(255,255,255,.25)'; g.beginPath(); g.arc(Math.random() * 512, Math.random() * 512, Math.random() * 14 + 3, 0, 7); g.fill(); }
      } else if (type === 'lime') {
        g.fillStyle = '#4f9a2a'; g.beginPath(); g.arc(256, 256, 256, 0, 7); g.fill();
        g.fillStyle = '#e8f5b0'; g.beginPath(); g.arc(256, 256, 230, 0, 7); g.fill();
        g.fillStyle = '#b5dd5a';
        for (let i = 0; i < 9; i++) { const a = i / 9 * Math.PI * 2; g.beginPath(); g.moveTo(256, 256); g.arc(256, 256, 210, a + .05, a + Math.PI * 2 / 9 - .05); g.closePath(); g.fill(); }
        g.fillStyle = '#e8f5b0'; g.beginPath(); g.arc(256, 256, 22, 0, 7); g.fill();
      }
      const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
    }

    function cup(dark) {
      const prof = [V(0, -.62), V(.5, -.62), V(.56, -.56), V(.7, .1), V(.8, .62), V(.77, .66), V(.72, .6), V(.63, .1), V(.5, -.5), V(0, -.5)];
      const body = new THREE.Mesh(new THREE.LatheGeometry(prof, 96), phys(C1, { side: THREE.DoubleSide }));
      const handle = new THREE.Mesh(new THREE.TorusGeometry(.27, .075, 24, 64, Math.PI * 1.25), phys(C1));
      handle.position.set(.78, .06, 0); handle.rotation.z = -Math.PI * .62;
      const liquid = new THREE.Mesh(new THREE.CircleGeometry(.735, 64), new THREE.MeshStandardMaterial({ map: surfaceTex(dark ? 'dark' : 'latte'), roughness: .25 }));
      liquid.rotation.x = -Math.PI / 2; liquid.position.y = .5;
      const saucer = new THREE.Mesh(new THREE.LatheGeometry([V(0, -.72), V(.9, -.71), V(1.35, -.6), V(1.38, -.56), V(1.3, -.58), V(.9, -.66), V(0, -.67)], 96), phys(C2, { side: THREE.DoubleSide }));
      const g = new THREE.Group(); g.add(body, handle, liquid, saucer);
      if (dark) { const rimR = new THREE.Mesh(new THREE.TorusGeometry(.785, .018, 12, 96), phys(ACC, { metalness: 1, roughness: .2 })); rimR.rotation.x = Math.PI / 2; rimR.position.y = .645; g.add(rimR); }
      return g;
    }
    function olla() {
      const prof = [V(0, -.75), V(.45, -.75), V(.78, -.45), V(.98, 0), V(.92, .32), V(.7, .55), V(.6, .66), V(.68, .78), V(.64, .8), V(.53, .7), V(.5, .62), V(0, .6)];
      const mat = phys(C1, { roughness: .75, clearcoat: .2, side: THREE.DoubleSide });
      const body = new THREE.Mesh(new THREE.LatheGeometry(prof, 96), mat);
      const band = new THREE.Mesh(new THREE.TorusGeometry(.975, .035, 12, 96), phys(C2, { roughness: .6 })); band.rotation.x = Math.PI / 2; band.position.y = .02;
      const band2 = band.clone(); band2.scale.setScalar(.93); band2.position.y = .22;
      const h1 = new THREE.Mesh(new THREE.TorusGeometry(.17, .05, 16, 40, Math.PI), mat); h1.position.set(.78, .5, 0); h1.rotation.z = -Math.PI / 2;
      const h2 = h1.clone(); h2.position.x = -.78; h2.rotation.z = Math.PI / 2;
      const mole = new THREE.Mesh(new THREE.CircleGeometry(.52, 64), new THREE.MeshStandardMaterial({ map: surfaceTex('mole'), roughness: .35 }));
      mole.rotation.x = -Math.PI / 2; mole.position.y = .63;
      const g = new THREE.Group(); g.add(body, band, band2, h1, h2, mole); g.scale.setScalar(1.05); return g;
    }
    function copa() {
      const glass = new THREE.MeshPhysicalMaterial({ color: 0xffffff, transmission: 1, thickness: .35, roughness: .04, ior: 1.45, transparent: true, side: THREE.DoubleSide });
      const prof = [V(0, -.95), V(.55, -.95), V(.57, -.9), V(.1, -.82), V(.08, -.3), V(.45, -.1), V(.78, .55), V(.82, .8), V(.79, .8), V(.75, .56), V(.42, -.06), V(0, -.24)];
      const body = new THREE.Mesh(new THREE.LatheGeometry(prof, 96), glass);
      const liq = new THREE.Mesh(new THREE.LatheGeometry([V(0, -.2), V(.4, -.04), V(.7, .5), V(0, .5)], 96), new THREE.MeshPhysicalMaterial({ map: surfaceTex('cocktail'), roughness: .2, transmission: .3, thickness: 1 }));
      const g = new THREE.Group(); g.add(liq, body);
      // borde de chamoy y chile
      const rimC = new THREE.Mesh(new THREE.TorusGeometry(.81, .045, 16, 96), phys(new THREE.Color('#c8321c'), { roughness: .9, clearcoat: 0 }));
      rimC.rotation.x = Math.PI / 2; rimC.position.y = .8; g.add(rimC);
      const straw = new THREE.Mesh(new THREE.CylinderGeometry(.035, .035, 1.6, 16), phys(new THREE.Color(col('--accent'))));
      straw.position.set(.25, .75, -.1); straw.rotation.z = -.35; g.add(straw);
      const lime = new THREE.Mesh(new THREE.CylinderGeometry(.32, .32, .06, 48), [new THREE.MeshStandardMaterial({ color: '#4f9a2a' }), new THREE.MeshStandardMaterial({ map: surfaceTex('lime') }), new THREE.MeshStandardMaterial({ map: surfaceTex('lime') })]);
      lime.position.set(-.62, .82, .2); lime.rotation.set(1.1, 0, .5); g.add(lime);
      return g;
    }

    const T = C.scene;
    if (T === 'olla') hero.add(olla()); else if (T === 'copa') hero.add(copa()); else if (T !== 'kawaii') hero.add(cup(T === 'dark'));
    hero.rotation.set(.32, -.5, 0);

    // elementos flotantes
    const floatGeo = {
      bean: () => { const m = new THREE.Mesh(new THREE.SphereGeometry(.13, 24, 16), phys(T === 'dark' ? ACC : new THREE.Color('#5a3420'), { roughness: .35, metalness: T === 'dark' ? .9 : 0 })); m.scale.set(1, .7, 1.35); return m; },
      cinnamon: () => new THREE.Mesh(new THREE.CylinderGeometry(.05, .05, .7, 16), phys(new THREE.Color('#8a4b22'), { roughness: .8 })),
      chile: () => { const m = new THREE.Mesh(new THREE.ConeGeometry(.08, .55, 16), phys(new THREE.Color('#8e1b12'), { roughness: .3 })); return m; },
      lime: () => new THREE.Mesh(new THREE.CylinderGeometry(.18, .18, .04, 32), [new THREE.MeshStandardMaterial({ color: '#4f9a2a' }), new THREE.MeshStandardMaterial({ map: surfaceTex('lime') }), new THREE.MeshStandardMaterial({ map: surfaceTex('lime') })]),
      boba: () => new THREE.Mesh(new THREE.SphereGeometry(.14, 32, 24), phys(new THREE.Color(col('--obj')), { roughness: .2 })),
      boba2: () => new THREE.Mesh(new THREE.SphereGeometry(.12, 32, 24), phys(new THREE.Color('#7fdccb'), { roughness: .2 })),
      star: () => { const s = new THREE.Shape(); for (let i = 0; i < 10; i++) { const r = i % 2 ? .08 : .2, a = i / 10 * Math.PI * 2; s[i ? 'lineTo' : 'moveTo'](Math.sin(a) * r, Math.cos(a) * r); }
        return new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: .07, bevelEnabled: true, bevelSize: .02, bevelThickness: .02, bevelSegments: 3 }), phys(new THREE.Color('#ffd36e'))); },
      bubble: () => new THREE.Mesh(new THREE.SphereGeometry(.09, 24, 16), new THREE.MeshPhysicalMaterial({ color: 0xffffff, transmission: 1, thickness: .2, roughness: 0, transparent: true })),
      heart: () => { const s = new THREE.Shape(); s.moveTo(0, -.15); s.bezierCurveTo(-.3, .05, -.15, .25, 0, .1); s.bezierCurveTo(.15, .25, .3, .05, 0, -.15);
        return new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: .06, bevelEnabled: true, bevelSize: .03, bevelThickness: .03, bevelSegments: 4 }), phys(ACC)); }
    };
    const kinds = { kawaii: ['heart', 'boba', 'star', 'boba2'], cup: ['bean', 'bean', 'heart'], dark: ['bean'], olla: ['cinnamon', 'chile', 'bean'], copa: ['lime', 'bubble', 'bubble'] }[T] || ['bean'];
    const N = T === 'kawaii' ? (mobile ? 14 : 26) : (mobile ? 10 : 18);
    for (let i = 0; i < N; i++) {
      const m = floatGeo[kinds[i % kinds.length]]();
      const r = T === 'kawaii' ? 1.2 + Math.random() * 2.6 : 1.7 + Math.random() * 1.1, a = Math.random() * Math.PI * 2;
      m.userData = { r, a, y: (Math.random() - .5) * 3, sp: (.15 + Math.random() * .25) * (Math.random() < .5 ? -1 : 1), rs: new THREE.Vector3(Math.random(), Math.random(), Math.random()).multiplyScalar(.02) };
      m.rotation.set(Math.random() * 6, Math.random() * 6, Math.random() * 6);
      group.add(m); floaters.push(m);
    }
    // vapor / partículas
    const PN = 160, pg = new THREE.BufferGeometry(), pos = new Float32Array(PN * 3), seed = new Float32Array(PN);
    for (let i = 0; i < PN; i++) { pos[i * 3] = (Math.random() - .5) * .9; pos[i * 3 + 1] = .3 + Math.random() * 2; pos[i * 3 + 2] = (Math.random() - .5) * .9; seed[i] = Math.random(); }
    pg.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const sc = document.createElement('canvas'); sc.width = sc.height = 64; const sg = sc.getContext('2d');
    const gr = sg.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); sg.fillStyle = gr; sg.fillRect(0, 0, 64, 64);
    const steam = new THREE.Points(pg, new THREE.PointsMaterial({ size: T === 'copa' ? .06 : .35, map: new THREE.CanvasTexture(sc), transparent: true, opacity: T === 'copa' ? .9 : (T === 'olla' ? .1 : .2), depthWrite: false, color: T === 'dark' ? '#ffe7b0' : '#ffffff' }));
    steam.position.y = .55; if (T !== 'kawaii') hero.add(steam);

    const mouse = { x: 0, y: 0 };
    addEventListener('pointermove', e => { mouse.x = e.clientX / innerWidth - .5; mouse.y = e.clientY / innerHeight - .5; });

    function size() {
      const w = canvas.clientWidth, h = canvas.clientHeight;
      renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix();
      group.position.x = mobile ? 0 : (w > 1100 ? 1.7 : 1.2);
      group.position.y = mobile ? 1.55 : 0;
      group.scale.setScalar(mobile ? .62 : 1);
    }
    size(); addEventListener('resize', size);

    let visible = true;
    new IntersectionObserver(e => visible = e[0].isIntersecting).observe(canvas);
    const clock = new THREE.Clock();
    renderer.setAnimationLoop(() => {
      if (!visible) return;
      const t = clock.getElapsedTime(), p = scroll3d.p;
      hero.rotation.y += reduce ? 0 : .004;
      hero.position.y = Math.sin(t * 1.2) * .08;
      group.rotation.x += ((mouse.y * .35 + p * .9) - group.rotation.x) * .05;
      group.rotation.z += ((-mouse.x * .2) - group.rotation.z) * .05;
      hero.rotation.y += (mouse.x * .02);
      cam.position.z = 7.2 - p * 2.2; cam.position.y = .4 + p * 1.2; cam.lookAt(group.position.x * .4, 0, 0);
      floaters.forEach(m => {
        const u = m.userData; u.a += u.sp * .01;
        m.position.set(Math.cos(u.a) * u.r, u.y + Math.sin(t + u.r) * .15 + p * u.r * .8, Math.sin(u.a) * u.r * .6);
        m.rotation.x += u.rs.x; m.rotation.y += u.rs.y;
      });
      const arr = pg.attributes.position.array;
      for (let i = 0; i < PN; i++) {
        arr[i * 3 + 1] += .006 + seed[i] * .006;
        arr[i * 3] += Math.sin(t * 2 + seed[i] * 10) * .002;
        if (arr[i * 3 + 1] > 2.4) { arr[i * 3 + 1] = .3; arr[i * 3] = (Math.random() - .5) * .8; }
      }
      pg.attributes.position.needsUpdate = true;
      renderer.render(scene, cam);
    });
    return { group };
  }
})();
/* aviso de cookies + mapa bajo demanda */
(() => {
  const ck = document.querySelector('.cookie');
  let ok = false; try { ok = localStorage.getItem('ck-ok') === '1'; } catch (e) {}
  if (ck && !ok) { ck.hidden = false; ck.querySelector('button').addEventListener('click', () => { try { localStorage.setItem('ck-ok', '1'); } catch (e) {} ck.hidden = true; }); }
  document.querySelectorAll('[data-map]').forEach(b => b.addEventListener('click', () => {
    const f = document.createElement('iframe'); f.src = b.dataset.map; f.title = 'Mapa'; f.loading = 'lazy';
    const box = b.closest('.map'); box.innerHTML = ''; box.appendChild(f);
  }));
})();
