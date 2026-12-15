// Compares the live results page in the tab with readKeyword, tile by tile. Run it on https://www.knuspr.de/suche?q=... after knuspr-reader.js.
// Good result: fieldDiffs [] and adLabels 0. When "similar" is false, orderDiffAt, onlyLive and onlyRead must be empty too.
// When "similar" is true, Knuspr changes the order and some products at each load, so the fields are compared by product ID.
(async () => {
  const kw = new URL(location.href).searchParams.get('q'), sleep = ms => new Promise(r => setTimeout(r, ms)), norm = s => (s || '').replace(/[‎‏]/g, '').replace(/\s+/g, ' ').trim();
  for (let i = 0, h = 0, same = 0; i < 120 && same < 14; i++) { window.scrollBy(0, 800); await sleep(350); const n = document.querySelectorAll('[data-test="productCard"]').length + scrollY; same = n === h ? same + 1 : 0; h = n; }
  const r = await readKeyword(kw), part = (e, t) => { const x = e.querySelector('[data-test="' + t + '"]'); return norm(x && x.innerText); };
  const live = [...document.querySelectorAll('[data-test="products-grid"] [data-test^="productCard-AVAILABLE-"], [data-test="products-grid"] [data-test^="productCard-UNAVAILABLE-"]')]
    .map(e => ({ id: e.dataset.test.match(/\d+$/)[0], off: /UNAVAILABLE/.test(e.dataset.test), t: norm(e.innerText), e }));
  const eur = n => n.toFixed(2).replace('.', ','), orderDiffAt = [], fieldDiffs = [];
  const byId = new Map(r.hits.map(h => [h.product_id, h])), onlyLive = live.filter(x => !byId.has(x.id)).map(x => x.id), onlyRead = r.hits.filter(h => !live.some(x => x.id === h.product_id)).map(h => h.product_id);
  live.forEach((x, i) => { const f = byId.get(x.id); if ((r.hits[i] || {}).product_id !== x.id) orderDiffAt.push(i + 1); if (!f) return;
    const no = (k, ok) => { if (!ok) fieldDiffs.push([i + 1, f.product_id, k, f[k], x.t.slice(0, 200)]); }, price = part(x.e, 'productCard-body-price-price').replace(/\D/g, '');
    no('name', part(x.e, 'productCard-body-name').includes(f.name)); no('price', price.endsWith(eur(f.price).replace(',', '')));
    no('original_price', f.original_price ? x.t.includes(eur(f.original_price) + ' €') : !part(x.e, 'productCard-body-price-sale')); no('unit_price', !f.unit_price || x.t.includes(f.unit_price)); no('size', x.t.includes(f.size));
    no('promotions', f.promotions.every(p => x.t.includes(p))); no('badges', f.badges.every(b => x.t.includes(b))); no('availability', x.off === (f.availability !== 'Available') && (!x.off || x.t.includes(f.availability)));
    // what is left of the tile text after all known fields: a text here is something that the reader does not collect
    let rest = x.t; [f.name, f.size, f.unit_price, ...f.promotions, ...f.badges, f.availability, f.original_price ? eur(f.original_price) + ' €' : '', 'Ähnliches finden'].filter(Boolean).forEach(s => { rest = rest.replace(s, ' '); });
    rest = norm(rest.replace(/(ca\. )?\b\d{3,6}\b €/, ' ')); if (rest) fieldDiffs.push([i + 1, f.product_id, 'text not collected', rest, '']); });
  const main = norm((document.querySelector('[data-test="search-results-title"]') || {}).innerText);
  return JSON.stringify({ kw, title: main, site_total: r.site_total, similar: r.similar, live: live.length, read: r.hits.length, orderDiffAt, onlyLive, onlyRead, fieldDiffs, adLabels: (document.body.innerText.match(/Gesponsert|Anzeige|Sponsored/g) || []).length }); })()
