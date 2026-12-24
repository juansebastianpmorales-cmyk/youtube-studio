// exporta textos y sonidos de las historias a JSON (sin 3D)
import make1 from './stories.js'; import make2 from './stories2.js'; import make3 from './stories3.js'; const make = E => ({...make1(E), ...make2(E), ...make3(E)}); const st = make(new Proxy({}, {get: () => () => 0})); for (const k in st) st[k].lines.forEach(l => l.shots = l.shots.map(s => s.at)); console.log(JSON.stringify(st));
