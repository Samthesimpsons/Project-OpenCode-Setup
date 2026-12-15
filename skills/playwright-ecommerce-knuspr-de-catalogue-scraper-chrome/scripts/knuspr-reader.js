// Knuspr.de reader: readKeyword(keyword) gives every product that one load of the results page shows, in the order of the page. It opens no product pages.
// Two loads of the same keyword can differ (see "Unstable keywords" in SKILL.md), so run.py calls it more than once.
// Two requests of the site's own page give the data: "search-metadata" has the order, brand and category, and "products/card" has what the tile shows
// (price, badges, stock). The cards come back in another order, so the rank always comes from search-metadata.
// A value = the site shows it. "", [] or 0 = the site shows nothing. null = the site never gives it.
(() => {
  const LIMIT = 30, sleep = ms => new Promise(r => setTimeout(r, ms)), eur = n => n.toFixed(2).replace('.', ',') + ' €';
  const clean = s => String(s == null ? '' : s).replace(/[‎‏]/g, '').replace(/\s+/g, ' ').trim();
  const get = async url => { const r = await fetch(url, { credentials: 'include', headers: { Accept: 'application/json' } });
    if (!r.ok) throw new Error((r.status === 403 || r.status === 429 ? 'BLOCKED: ' : '') + 'HTTP ' + r.status + ' ' + url.slice(0, 120));
    return r.json(); };
  window.knUrl = kw => 'https://www.knuspr.de/suche?q=' + encodeURIComponent(kw) + '&companyId=1';
  window.knPlace = async () => ((await get('/services/frontend-service/first-delivery?reasonableDeliveryTime=true')).data || {}).deliveryLocationText || '';
  const search = async (kw, offset) => { const u = new URLSearchParams({ search: kw, offset, limit: LIMIT, companyId: 1, filterData: '{"filters":[]}', canCorrect: true });   // the offset must be a multiple of the limit
    const j = await get('/services/frontend-service/search-metadata?' + u); if (!j.data || !Array.isArray(j.data.productList)) throw new Error('no search data for ' + kw); return j.data; };
  const tile = (p, c, place) => { const pr = c.prices, st = c.stock, sale = pr.salePrice != null && pr.salePrice < pr.originalPrice, text = b => clean(b.text || b.slug);
    if (pr.currency !== 'EUR') throw new Error('currency is ' + pr.currency);
    const shown = c.badges.filter(b => b.position !== 'CTA_BUTTON' && text(b)), offer = b => b.position === 'PRICE' && /%|bis |Stk|Stück|gratis|Preis/i.test(text(b));
    const free = st.availabilityStatus === 'AVAILABLE';
    return { ...place, product_id: String(p.productId), url: 'https://www.knuspr.de/' + p.baseLink, name: clean(p.productName), brand: clean(p.brand),
      category: [...(p.categories || [])].sort((a, b) => a.level - b.level).map(x => clean(x.name)).join(' > '), size: clean(c.textualAmount),
      price: sale ? pr.salePrice : pr.originalPrice == null ? '' : pr.originalPrice, original_price: sale ? pr.originalPrice : null, unit_price: pr.unitPrice ? eur(pr.unitPrice) + '/' + c.unit : '',
      // An ad would have an impression ID or another promotion type. The raw values stay in the data, so a change is visible.
      placement: p.impressionId || p.productPromotionType !== 'STANDARD' ? 'Sponsored' : 'Organic', promotion_type: p.productPromotionType,
      availability: free ? 'Available' : clean(st.availabilityReason || p.unavailabilityReason) || 'Not available', stock_qty: st.maxAvailableAmount, stock_is_limit: st.maxBasketAmountReason === 'ALLOWED',
      promotions: [...new Set([pr.saleText, ...shown.filter(offer).map(text)].map(clean).filter(Boolean))], badges: [...new Set(shown.filter(b => !offer(b)).map(text))],
      origin: clean(p.coo), ratings: c.ratings, image: (c.image || {}).path || '', seller: 'Knuspr', seller_type: '1P' }; };
  let place = '';                                                   // checked once for each page load: run.py opens a page for each keyword
  window.readKeyword = async (kw, pause = 4000) => {
    const list = []; let first = null; place = place || await knPlace();
    if (place !== 'Berlin') throw new Error('BLOCKED: delivery place is "' + place + '", not Berlin (10115)');
    for (let offset = 0; offset < 3000; offset += LIMIT) { if (offset) await sleep(pause * (0.7 + 0.6 * Math.random()));
      const d = await search(kw, offset); first = first || d; const L = d.productList; if (!L.length) break;
      const cards = await get('/api/v1/products/card?' + L.map(p => 'products=' + p.productId).join('&') + '&categoryType=normal'), by = new Map(cards.map(c => [c.productId, c]));
      for (const p of L) { if (list.some(x => x.product_id === String(p.productId))) continue;   // the list can move by one product between two pages
        const c = by.get(p.productId); if (!c) throw new Error('no tile data for product ' + p.productId);
        list.push(tile(p, c, { keyword: kw, position: list.length + 1, page: offset / LIMIT + 1 })); }
      if (L.length < LIMIT) break; }
    return { keyword: kw, url: knUrl(kw), site_total: first.totalHits, corrected: first.correctedSearch, similar: !!first.hybridSearchUsed, companies: first.companies.map(c => [c.name, c.totalHits]), place, read_at: new Date().toISOString(), hits: list }; };
  return 'knuspr reader loaded'; })()
