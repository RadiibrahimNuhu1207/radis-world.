{% load static %}/* Radi's World service worker: offline app shell + daily push notifications. */
const CACHE = "radi-v10";
const PAGES = "radi-pages";          // comic pages and pictures seen once open instantly next time (kept across updates)
const AUDIO = "radi-audio";            // audiobooks saved for offline listening (kept across updates)
const SHELL = ["/", {% for s in shell %}"{{ s }}", {% endfor %}];

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE && k !== AUDIO && k !== PAGES).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", event => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  const pic = /\.(jpe?g|png|webp)$/i.test(url.pathname);
  if (pic && (url.hostname.endsWith("github.io") || url.hostname === "cdn.jsdelivr.net" || url.pathname.startsWith("/media/comics/") || url.pathname.startsWith("/media/thumbs/"))) {
    const far = url.origin !== location.origin;      // GitHub Pages and jsDelivr allow CORS, so the copy is a real (not opaque) one
    event.respondWith(caches.open(PAGES).then(c => c.match(req.url).then(hit => hit || fetch(far ? new Request(req.url, { mode: "cors", credentials: "omit" }) : req).then(res => {
      if (res.ok) { c.put(req.url, res.clone()); trim(c); }
      return res;
    }).catch(() => fetch(req)))));
    return;
  }
  if (url.origin !== location.origin) return;
  if (url.pathname.startsWith("/admin") || url.pathname.startsWith("/api/")) return;
  if (url.pathname.startsWith("/media/")) return;          // videos stream from the network
  if (req.mode === "navigate") {                                   // fresh page when online, saved copy when offline
    event.respondWith(
      fetch(req).then(res => { const copy = res.clone(); caches.open(CACHE).then(c => c.put("/", copy)); return res; })
        .catch(() => caches.match("/"))
    );
    return;
  }
  if (url.pathname.endsWith(".js") || url.pathname.endsWith(".css") || url.pathname.endsWith(".webmanifest")) {   // code and app manifest: fresh when online
    event.respondWith(
      fetch(req).then(res => { if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); } return res; })
        .catch(() => caches.match(req))
    );
    return;
  }
  event.respondWith(                                               // posters, sounds, icons: cache first
    caches.match(req).then(hit => hit || fetch(req).then(res => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }
      return res;
    }))
  );
});

let trimming = false;
async function trim(c){                    // keep the picture cache to about 400 pictures
  if(trimming) return; trimming = true;
  try{ const keys = await c.keys(); for(const k of keys.slice(0, Math.max(0, keys.length - 400))) await c.delete(k); }
  finally{ trimming = false; }
}

async function fromSaved(req){
  const cache = await caches.open(AUDIO);
  const hit = await cache.match(req.url, { ignoreSearch: true, ignoreVary: true });
  if(!hit) return null;
  const range = req.headers.get("range");
  if(!range) return hit;
  const blob = await hit.blob(), size = blob.size, m = /bytes=(\d*)-(\d*)/.exec(range);
  let start = m && m[1] ? +m[1] : 0, end = m && m[2] ? +m[2] : size - 1;
  if(m && !m[1] && m[2]){ start = size - +m[2]; end = size - 1; }
  end = Math.min(end, size - 1);
  if(start >= size) return new Response(null, { status: 416, headers: { "Content-Range": `bytes */${size}` } });
  return new Response(blob.slice(start, end + 1), { status: 206, statusText: "Partial Content", headers: {
    "Content-Type": hit.headers.get("Content-Type") || "audio/mpeg", "Content-Length": String(end - start + 1),
    "Content-Range": `bytes ${start}-${end}/${size}`, "Accept-Ranges": "bytes" } });
}

self.addEventListener("push", event => {
  let d = {};
  try { d = event.data.json(); } catch (e) { d = { body: event.data ? event.data.text() : "" }; }
  event.waitUntil(self.registration.showNotification(d.title || "Radi's World", {
    body: d.body || "",
    icon: d.icon || "{% static 'world/icons/icon-192.png' %}",
    badge: "{% static 'world/icons/icon-192.png' %}",
    image: d.image || undefined,
    tag: "radi-daily",
    data: { url: d.url || "/" }
  }));
});

self.addEventListener("notificationclick", event => {
  event.notification.close();
  const url = (event.notification.data && event.notification.data.url) || "/";
  event.waitUntil(clients.matchAll({ type: "window", includeUncontrolled: true }).then(wins => {
    for (const w of wins) { if ("focus" in w) { w.navigate(url); return w.focus(); } }
    return clients.openWindow(url);
  }));
});
