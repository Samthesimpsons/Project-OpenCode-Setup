// Compares the live results page in the tab with a fetched copy of the same URL, tile by tile. Run it on a results page after the helpers.
// Good result: organicDiffAt [] and fieldDiffs []. Ads can change between two loads, so adSlotsSame can be false and the cause is then Kaufland.
(async () => {
  const sp = new URL(location.href).searchParams, page = +(sp.get('page') || 1), r = await listPage({ url: kfUrl(sp.get('search_value')) }, page);
  const norm = s => (s || '').replace(/\s+/g, ' ').trim(), eur = kfEur;
  // Only direct children are result places. A row inside the grid can hold a strip of sponsored "top rated" products.
  const live = [...document.querySelectorAll('.list-pages-product-tiles__wrapper > [data-testid$="--product-tile"]')].map(e => norm(e.innerText)).map(t => ({ t, ad: /^Gesponsert/.test(t) }));
  const other = [...document.querySelectorAll('.list-pages-product-tiles__wrapper > *')].filter(e => !/--product-tile$/.test(e.dataset.testid || '')).map(e => norm(e.innerText).slice(0, 60));
  const L = live.filter(x => !x.ad), F = r.tiles.filter(x => x.placement === 'Organic'), organicDiffAt = [], fieldDiffs = [];
  L.forEach((x, i) => { const f = F[i]; if (!f || !x.t.includes(norm(f.name))) { organicDiffAt.push(i + 1); return; }
    const t = x.t.replace(norm(f.name), ' '), no = (k, ok) => { if (!ok) fieldDiffs.push([i + 1, f.product_id, k, f[k], t.slice(0, 260)]); };
    no('price', f.price === '' || t.includes(eur(f.price)));
    no('original_price', f.original_price ? t.includes(eur(f.original_price)) : !/ -\d+\s?% /.test(t));
    no('unit_price', f.unit_price ? t.includes(f.unit_price) : !/€\/\d/.test(t));
    no('review_count', f.review_count ? t.includes('Anzahl Bewertungen: ' + f.review_count) : !/Anzahl Bewertungen/.test(t));
    no('rating', !f.review_count || t.includes((Math.round(f.rating * 10) / 10).toFixed(1).replace('.', ',') + ' von 5'));
    no('delivery', t.includes(f.delivery.split(' | ')[0]));
    no('badges', f.badges.includes('Hammer-Preis') === /Hammer-Preis/.test(t));
    no('badges', f.badges.includes('Bestseller') === /^Bestseller /.test(x.t));
    no('promotions', f.promotions.some(p => /Gutschein/.test(p)) === /Gutschein/.test(t) && f.promotions.some(p => /ab \d+ Stück/.test(p)) === /% ab \d+ Stück/.test(t)); });
  return JSON.stringify({ keyword: sp.get('search_value'), page, total: r.total, pages: r.pages, liveTiles: live.length, fetchedTiles: r.tiles.length, notProducts: other, adSlotsSame: live.map(x => +x.ad).join('') === r.tiles.map(x => +(x.placement === 'Sponsored')).join(''), organicDiffAt, fieldDiffs }); })()
