/* Cache only the public example shell. Connected rooms never register this worker. */
'use strict';
const CACHE='commonroom-example-v040';
const ROOT=new URL('./',self.location.href);
const ASSETS=['./','./app.js','./style.css','./install.js','./manifest.webmanifest','./icon-192.png','./icon-512.png','./icon-maskable-512.png','./apple-touch-icon.png'];
self.addEventListener('install',event=>event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(ASSETS))));
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('commonroom-example-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',event=>{
 const url=new URL(event.request.url);
 if(event.request.method!=='GET'||url.origin!==ROOT.origin||event.request.headers.has('Authorization'))return;
 // Explicit shell allowlist: never cache API/MCP, tokens or room responses.
 const allowed=ASSETS.map(path=>new URL(path,ROOT).pathname);
 if(!allowed.includes(url.pathname)||url.search)return;
 event.respondWith(fetch(event.request).then(response=>{
  if(response.ok){const copy=response.clone();event.waitUntil(caches.open(CACHE).then(cache=>cache.put(event.request,copy)));}
  return response;
 }).catch(()=>caches.match(event.request)));
});
