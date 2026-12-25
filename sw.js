// Lets Mutter Stutter open and run without a signal.
// The page: newest version first. The saved copy is used only if the network or server fails, or takes over four seconds.
// Art: saved copy first. It never changes in place, because its folders are versioned (mouth/v1/, then mouth/v2/; fun/v1/, then fun/v2/).
const PAGE='mutter-page-v1',ART='mutter-art-v1',HOME=new URL('./',self.location).href,REWARDS=['fun/v1/star.webp','fun/v1/bubble.webp'];
self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(Promise.all([caches.open(PAGE).then(c=>c.add(HOME)),caches.open(ART).then(c=>c.addAll(REWARDS))]).catch(()=>{}))});
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
const good=r=>r.ok&&r.type==='basic'&&!r.redirected;             // never save an error or a sign-in page in place of the app
async function page(request){
 const c=await caches.open(PAGE),fresh=fetch(request).then(r=>{if(good(r))c.put(HOME,r.clone());return r});
 const r=await Promise.race([fresh.catch(()=>null),new Promise(late=>setTimeout(late,4000))]);
 return r&&r.status<500?r:await c.match(HOME)||fresh;
}
async function art(request){
 const c=await caches.open(ART),saved=await c.match(request);if(saved)return saved;
 const r=await fetch(request);if(good(r))c.put(request,r.clone());return r;
}
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==self.location.origin)return;
 if(e.request.mode==='navigate'&&u.pathname===new URL(HOME).pathname)e.respondWith(page(e.request));
 else if(/\/(mouth|fun)\/v\d/.test(u.pathname))e.respondWith(art(e.request));
});
