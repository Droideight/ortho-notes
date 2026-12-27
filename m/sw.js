// 骨科講義手機版：解密並離線提供私人講義
const VERSION='9575f0ff32be';
const FILES=["img01-xray.html", "img02-balance.html", "img02-deform.html", "img03-mri.html", "img04-ctnm.html", "index.html", "ls01-3d.html", "ls01.html", "neuro00.html", "neuro01.html", "neuro02.html", "sim01-plan.html", "sim01.html"];
const CACHE='ortho-m-'+VERSION;
const SHELL=['./','index.html','manifest.webmanifest','icon-180.png','icon-512.png','d/meta.json','p/lib/three.min.js','p/lib/OrbitControls.js'];
const BAR="<div id=\"om-bar\"><button type=\"button\" onclick=\"history.back()\">‹ 上一頁</button><a href=\"index.html\">目錄</a></div><style id=\"om-bar-css\">html{scroll-padding-top:calc(44px + env(safe-area-inset-top))}#om-bar{position:sticky;top:0;z-index:2147483647;display:flex;gap:6px;align-items:center;margin:-12px -8px 12px;padding:calc(5px + env(safe-area-inset-top)) calc(8px + env(safe-area-inset-right)) 5px calc(8px + env(safe-area-inset-left));background:#ece9d8;border-bottom:1px solid #808080;font:14px \"PMingLiU\",\"新細明體\",\"Times New Roman\",serif}#om-bar>*{font:inherit;line-height:1.2;border-radius:2px;padding:6px 12px;white-space:nowrap}#om-bar button{background:#f0f0f0;color:#000;border:1px solid #808080}#om-bar a{background:#1f3a60;color:#fff;border:1px solid #1f3a60;text-decoration:none}</style>";
// 把上一頁／目錄列放在 <body> 最前面（sticky 置頂，不浮在內容上），並讓 safe-area 生效
function omInject(html,BAR){
  html=html.replace(/<meta name="viewport" content="([^"]*)"/i,(m,c)=>c.includes('viewport-fit')?m:'<meta name="viewport" content="'+c+',viewport-fit=cover"');
  const m=html.match(/<body[^>]*>/i);
  return m?html.slice(0,m.index+m[0].length)+BAR+html.slice(m.index+m[0].length):BAR+html;
}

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
    html=omInject(html,BAR);
    return new Response(html,{headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'}});
  }catch(err){return Response.redirect(new URL('index.html?bad=1',self.registration.scope).href,302);}
}
