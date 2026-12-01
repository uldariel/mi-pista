// Mi pista: keeps the app and the class clips on the phone so it works offline
const V='mi-pista-v3';
const CORE=["./", "index.html", "manifest.webmanifest", "icon-192.png", "icon-512.png", "icon-maskable-512.png"];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
async function ranged(req,res){const range=req.headers.get('range');if(!range||res.status!==200)return res;
 const m=/bytes=(\d*)-(\d*)/.exec(range),buf=await res.arrayBuffer(),size=buf.byteLength;if(!m)return res;
 let a=m[1]===''?size-(+m[2]):+m[1],b=m[1]!==''&&m[2]!==''?+m[2]:size-1;a=Math.max(0,a);b=Math.min(b,size-1);
 return new Response(buf.slice(a,b+1),{status:206,statusText:'Partial Content',headers:{'Content-Type':res.headers.get('Content-Type')||'video/mp4','Content-Range':`bytes ${a}-${b}/${size}`,'Content-Length':String(b-a+1),'Accept-Ranges':'bytes'}})}
self.addEventListener('fetch',e=>{const req=e.request,url=new URL(req.url);
 if(req.method==='POST'&&url.origin===location.origin&&url.pathname.endsWith('/share')){
  e.respondWith((async()=>{try{const fd=await req.formData(),c=await caches.open('mi-pista-inbox');
   for(const f of fd.getAll('video')){if(f&&f.size)await c.put(new Request(new URL('inbox/'+Date.now()+'-'+Math.random().toString(36).slice(2),self.registration.scope).href),
    new Response(f,{headers:{'Content-Type':f.type||'video/mp4','X-Name':encodeURIComponent(f.name||'Vídeo compartido')}}))}}catch(err){}
   return Response.redirect(new URL('./?compartido=1',self.registration.scope).href,303)})());return}
 if(req.method!=='GET')return;
 if(url.origin===location.origin){
  const fresh=req.mode==='navigate'||/\/(index\.html|sw\.js|manifest\.webmanifest)?$/.test(url.pathname);
  if(fresh){e.respondWith((async()=>{const c=await caches.open(V);try{const res=await fetch(req,{cache:'no-store'});if(res.ok)c.put(req.mode==='navigate'?'index.html':req,res.clone());return res}
   catch(err){return await c.match(req,{ignoreSearch:true})||await c.match('index.html')||new Response('Sin conexión',{status:503})}})());return}
  e.respondWith((async()=>{const c=await caches.open(V);const hit=await c.match(req,{ignoreSearch:true,ignoreVary:true})||(req.mode==='navigate'?await c.match('index.html'):null);
   if(hit)return ranged(req,hit.clone());
   try{const res=await fetch(req);if(res.ok&&!req.headers.get('range'))c.put(req,res.clone());return res}catch(err){return new Response('Sin conexión',{status:503})}})());
 }else if(/fonts\.(googleapis|gstatic)\.com$/.test(url.hostname)){
  e.respondWith(caches.open(V+'-fonts').then(async c=>{const hit=await c.match(req);if(hit)return hit;try{const res=await fetch(req);c.put(req,res.clone());return res}catch(err){return new Response('',{status:503})}}));
 }});
