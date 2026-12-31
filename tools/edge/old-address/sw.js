// Takes the place of the viewer's service worker at the old address (../README.md). A visitor who was there before gets the stored
// page first. That page finds this version, asks it to take over and loads again (viewer/offline.js): this worker answers nothing,
// so the page then comes from GitHub, and forwards.
self.addEventListener('message', e => { if (e.data?.type === 'activate') self.skipWaiting(); });
self.addEventListener('activate', e => e.waitUntil((async () => {
  await self.clients.claim();
  // other sites of the same github.io address may keep caches of their own
  for (const name of await caches.keys()) if (/^(shell-|models$|models-meta$)/.test(name)) await caches.delete(name);
  await self.registration.unregister();
})()));
