const cache = "vitrin-BUILD_ID";
self.addEventListener("install", (e) => {
  self.skipWaiting();
});
self.addEventListener("activate", (e) =>
  e.waitUntil(
    (async () => {
      for (const k of await caches.keys())
        if (k.startsWith("vitrin-") && k !== cache) await caches.delete(k);
      await self.clients.claim();
    })(),
  ),
);
self.addEventListener("fetch", (e) => {
  const u = new URL(e.request.url);
  if (
    e.request.method !== "GET" ||
    u.origin !== self.location.origin ||
    !u.pathname.startsWith("/cemre/") ||
    u.pathname.includes("/thumbs/")
  )
    return;
  e.respondWith(
    (async () => {
      const c = await caches.open(cache);
      const old = await c.match(e.request, { ignoreSearch: true });
      if (old && u.pathname.includes("/assets/")) return old;
      try {
        const fresh = await fetch(e.request, { cache: "no-cache" });
        if (fresh.ok) {
          await c.put(u.pathname, fresh.clone());
          return fresh;
        }
        return old || fresh;
      } catch {
        return old || Response.error();
      }
    })(),
  );
});
