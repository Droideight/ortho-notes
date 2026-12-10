// 骨科講義手機版：解密並離線提供私人講義
const VERSION='17abe0b0792b';
const FILES=["img01-xray.html", "img02-balance.html", "img02-deform.html", "img03-mri.html", "index.html", "ls01-3d.html", "ls01.html", "neuro01.html", "sim01-plan.html", "sim01.html"];
const CACHE='ortho-m-'+VERSION;
const SHELL=['./','index.html','manifest.webmanifest','icon-180.png','icon-512.png','d/meta.json','p/lib/three.min.js','p/lib/OrbitControls.js'];
const BAR="<div id=\"om-bar\" style=\"position:fixed;left:calc(8px + env(safe-area-inset-left));bottom:calc(8px + env(safe-area-inset-bottom));z-index:2147483647;display:flex;gap:6px;font:13px 'PMingLiU','新細明體','Times New Roman',serif\"><button type=\"button\" onclick=\"history.back()\" aria-label=\"上一頁\" style=\"font:inherit;background:#f0f0f0;color:#000;border:1px solid #808080;border-radius:2px;padding:6px 10px;opacity:.88\">上一頁</button><a href=\"index.html\" style=\"font:inherit;background:#1f3a60;color:#fff;border:1px solid #1f3a60;border-radius:2px;padding:6px 10px;text-decoration:none;opacity:.88\">目錄</a></div>";
self.addEventListener('install',e=>{
  e.waitUntil(caches.open(CACHE).then(c=>c.addAll(SHELL.concat(FILES.map(f=>'d/'+f+'.bin')).map(u=>new Request(u,{cache:'reload'})))).then(()=>self.skipWaiting()));
});
self.addEventListener('activate',e=>{
  e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('ortho-m-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));
});
function idbKey(){return new Promise((res)=>{const r=indexedDB.open('ortho-m',1);r.onupgradeneeded=()=>r.result.createObjectStore('kv');r.onerror=()=>res(null);r.onsuccess=()=>{const t=r.result.transaction('kv','readonly').objectStore('kv').get('key');t.onsuccess=()=>res(t.result||null);t.onerror=()=>res(null);};});}
async function fromCache(url){const c=await caches.open(CACHE);let r=await c.match(url);if(!r){r=await fetch(url);if(r.ok)c.put(url,r.clone());}return r;}
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);
  const base=new URL('./',self.registration.scope);
  if(u.origin!==base.origin||!u.pathname.startsWith(base.pathname))return;
  const rel=u.pathname.slice(base.pathname.length);
  const m=rel.match(/^p\/([^\/]*)$/);
  if(m&&(m[1]===''||m[1].endsWith('.html'))){e.respondWith(page(m[1]||'index.html'));return;}
  e.respondWith(caches.open(CACHE).then(c=>c.match(e.request,{ignoreSearch:true})).then(r=>r||fetch(e.request)));
});
async function page(name){
  const raw=await idbKey();
  if(!raw||!FILES.includes(name))return Response.redirect(new URL('index.html',self.registration.scope).href,302);
  try{
    const key=await crypto.subtle.importKey('raw',raw,'AES-GCM',false,['decrypt']);
    const buf=new Uint8Array(await (await fromCache(new URL('d/'+name+'.bin',self.registration.scope).href)).arrayBuffer());
    const pt=await crypto.subtle.decrypt({name:'AES-GCM',iv:buf.slice(0,12)},key,buf.slice(12));
    let html=new TextDecoder().decode(pt);
    const i=html.lastIndexOf('</body>');
    html=i>=0?html.slice(0,i)+BAR+html.slice(i):html+BAR;
    return new Response(html,{headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'}});
  }catch(err){return Response.redirect(new URL('index.html?bad=1',self.registration.scope).href,302);}
}
