// Tells Bing and the other IndexNow search engines (Google does not take part) that pages are new or changed. Sends the public addresses of the LIVE sitemap only.
//   node scripts/indexnow.mjs              every address of the sitemap
//   node scripts/indexnow.mjs rainele      only those that contain the word
// Run it after a release that changed the words of a page. The key is not a secret: it lies openly at /<key>.txt and only proves that the site's owner is sending.
const HOST = 'snapeyes.com';
const KEY = 'cf6bf7ac32afbe08527db2a2a8248879';
const filter = process.argv[2] ?? '';

const xml = await (await fetch(`https://${HOST}/sitemap.xml`)).text();
const urlList = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1].replace(/&amp;/g, '&')).filter((u) => u.includes(filter));
if (!urlList.length) throw new Error('no address of the sitemap matches');
const res = await fetch('https://api.indexnow.org/indexnow', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json; charset=utf-8' },
  body: JSON.stringify({ host: HOST, key: KEY, keyLocation: `https://${HOST}/${KEY}.txt`, urlList }),
});
// 200: taken; 202: taken, the key is still being checked
console.log(res.status, res.statusText, urlList.length, 'addresses', (await res.text()).slice(0, 200));
if (!res.ok) process.exit(1);
