/* 오분수학 서비스 워커
   - HTML·questions.json: 네트워크 우선 (업데이트 바로 반영), 오프라인일 때만 캐시
   - 아이콘·manifest: 캐시로 바로 응답하고 뒤에서 새로 받아 둔다
   - Firebase·폰트 등 다른 도메인과 GET이 아닌 요청은 건드리지 않는다 */
const PREFIX = 'obunmath-';
const CACHE = PREFIX + 'v1';
const PRECACHE = ['./', './questions.json', './manifest.json', './icons/icon-192.png', './icons/icon-512.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => { // github.io 도메인을 같이 쓰는 다른 앱의 캐시는 지우지 않는다
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith(PREFIX) && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

function save(key, res) {
  if (!res.ok || res.redirected) return Promise.resolve();
  const copy = res.clone();
  return caches.open(CACHE).then(c => c.put(key, copy)).catch(() => {});
}

async function networkFirst(e, key) {
  try {
    const res = await fetch(e.request, { cache: 'no-cache' }); // 브라우저 HTTP 캐시도 서버에 다시 확인
    e.waitUntil(save(key, res));
    return res;
  } catch (err) {
    const c = await caches.open(CACHE);
    const hit = await c.match(key) || (e.request.mode === 'navigate' ? await c.match('./') : null);
    if (hit) return hit;
    throw err;
  }
}

async function cacheThenUpdate(e, key) {
  const hit = await (await caches.open(CACHE)).match(key);
  const fresh = fetch(e.request).then(res => save(key, res).then(() => res));
  if (!hit) return fresh;
  e.waitUntil(fresh.catch(() => {}));
  return hit;
}

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  const key = url.origin + url.pathname; // 초대 코드 같은 쿼리는 캐시에 남기지 않는다
  if (e.request.mode === 'navigate' || /\.html$|\/questions\.json$/.test(url.pathname)) e.respondWith(networkFirst(e, key));
  else if (/\/icons\/[^/]+$|\/manifest\.json$/.test(url.pathname)) e.respondWith(cacheThenUpdate(e, key));
});
