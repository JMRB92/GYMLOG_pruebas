const CACHE='gymlog-pruebas-v2.0-alfa28-r6';
const SHELL=['./','./index.html','./css/base.css','./css/ui.css','./js/ui.js','./js/catalog.js','./js/training.js','./js/muscle.js','./js/stats.js','./js/planning.js','./js/calculators.js','./js/personal.js','./js/exchange.js','./js/coach.js','./js/privacy.js','./data/exercises-master.json','./manifest.webmanifest','./favicon.svg','./favicon-32.png','./apple-touch-icon.png','./icon-192.png','./icon-512.png','./icon-512-maskable.png','./gym-log-logo.png','./doblejota-logo.png','./assets-gymlog247-qr.png','./data/ejercicios.xlsx','./data/exercises-fallback.json','./data/routines.json','./config/pro-config.json','./assets/exercises/sin-imagen.svg'];
self.addEventListener('install',event=>{event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(SHELL)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',event=>{event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('gymlog-pruebas-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',event=>{
 const req=event.request;if(req.method!=='GET')return;const url=new URL(req.url);if(url.origin!==self.location.origin||!url.href.startsWith(self.registration.scope))return;
 event.respondWith(caches.open(CACHE).then(c=>c.match(req)).then(cached=>cached||fetch(req).then(res=>{if(res.ok){const copy=res.clone();caches.open(CACHE).then(c=>c.put(req,copy))}return res})));
});
