// Kaufland.de reader for the ECX engine: listPage(query, pageNo) reads one results page. It opens no product pages.
// Kaufland puts the data of every tile in a script of the page HTML. The live page deletes it after the load, so the reader takes it from fetched HTML.
// A value = the page shows it. "", [] or 0 = the page shows nothing. null = Kaufland never gives it.
(() => {
  window.kfUrl = kw => 'https://www.kaufland.de/s/?search_value=' + encodeURIComponent(kw);
  const PREFIX = 'window["APP_SHELL_SSR_STATE_@mf\\u002Fsearch-frontend';
  window.kfState = async url => {
    const html = await ECX.get(url), d = ECX.doc(html), src = [...d.querySelectorAll('script')].map(s => s.textContent).find(t => t.startsWith(PREFIX));
    if (!src) throw new Error('BLOCKED: no search data in the page (' + d.title + ', ' + html.length + ' characters)');
    const box = {}; new Function('window', src)(box); return Object.values(box)[0]; };
  const eur = window.kfEur = n => (([i, d]) => i.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + ',' + d + ' €')((Math.round(n * 100 + 1e-6) / 100).toFixed(2).split('.')), day = s => s ? s.slice(8, 10) + '.' + s.slice(5, 7) + '.' : '';
  // The texts that a shopper sees. An unknown badge code or voucher type stays in the workbook as the raw code.
  const BADGE = { top_price: 'Hammer-Preis', topseller: 'Bestseller' };
  const voucher = v => !v ? [] : [String(v.discount || v.title) + ' Gutschein' + (v.type && v.type !== 'VOUCHER_TYPE_DEFAULT' ? ' (' + v.type + ')' : '')];
  const deal = d => !d ? [] : [(d.image && d.image.alt) || d.badgeTrackingKey || 'Deal'];
  window.kfTile = p => { const pr = p.prices || {}, sh = p.shipping || {}, bp = pr.basePrice, se = p.seller || {}, direct = !!sh.isDirectSale;
    if (pr.currency && pr.currency !== 'EUR') throw new Error('BLOCKED: currency is ' + pr.currency);
    const was = [pr.strikeout && pr.strikeout.referencePrice, pr.rrp].find(x => x > pr.price), dates = [day((sh.dates || {}).earliest), day((sh.dates || {}).latest)].filter(Boolean);
    return {
      product_id: String(p.id), url: 'https://www.kaufland.de/product/' + p.id + '/', name: p.title, brand: (p.manufacturer || '').trim(), gtin: p.ean || '', category: (p.category || {}).name || '',
      price: pr.price == null ? '' : pr.price, original_price: was || null, unit_price: bp && bp.price ? eur(bp.price) + '/' + bp.unit : '',
      rating: Math.round((p.ratings || {}).average * 100) / 100 || 0, review_count: (p.ratings || {}).count || 0, placement: p.sponsoredAd ? 'Sponsored' : 'Organic',
      availability: p.isSoldOut ? 'Sold out' : sh.isAvailable === false ? 'Not available' : 'Available',
      delivery: [sh.rate == null ? '' : sh.rate === 0 ? 'Kostenloser Versand' : 'zzgl. ' + eur(sh.rate) + ' Versand', [...new Set(dates)].join(' - ')].filter(Boolean).join(' | '), shipping_fee: sh.rate == null ? null : sh.rate,
      seller: se.name || (direct ? 'Kaufland' : ''), seller_type: direct ? '1P' : se.name ? '3P' : '', promotions: [...voucher(pr.voucher), ...(p.volumeDiscount ? [p.volumeDiscount.discountPercent + '% ab ' + p.volumeDiscount.minQuantity + ' Stück'] : []), ...deal(p.seasonalDealBadge)], badges: (p.badges || []).map(b => BADGE[b] || (typeof b === 'string' ? b : JSON.stringify(b))),
      image: p.images && p.images[0] ? 'https://media.cdn.kaufland.de/product-images/400x400/' + p.images[0].imageHash + '.webp' : '', site_position: (p.additionalData || {}).absolutePosition || null
    }; };
  window.listPage = async (q, page) => { const u = new URL(q.url); if (page > 1) u.searchParams.set('page', page);
    const S = await kfState(u.href), R = S.storeData.products.productsResult, W = S.widgetFetchData['fetchProductTilesData-product-tiles-widget-lp'], raw = (W && W.data && W.data.products) || [];
    const got = S.storeData.filter.filterDetails;
    if (R.frontendRedirectUrl) throw new Error('keyword redirects to ' + R.frontendRedirectUrl);
    if (String(got.page) !== String(page)) throw new Error('asked for page ' + page + ', got page ' + got.page);
    if (R.products.length !== raw.length) throw new Error('page ' + page + ': ' + R.products.length + ' products in the result, ' + raw.length + ' with tile data');
    return { total: R.totalItemCount, pages: Math.ceil(R.totalItemCount / R.itemsPerPage), suggestion: R.spellingSuggestion, tiles: raw.map(kfTile), hasMore: raw.length > 0 && page * R.itemsPerPage < R.totalItemCount, raw }; };
  return 'kaufland reader loaded'; })()
