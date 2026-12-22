// exporta textos y sonidos de las historias a JSON (sin 3D)
import make from './stories.js'; const st = make(new Proxy({}, {get: () => () => 0})); for (const k in st) st[k].lines.forEach(l => l.shots = l.shots.map(s => s.at)); console.log(JSON.stringify(st));
