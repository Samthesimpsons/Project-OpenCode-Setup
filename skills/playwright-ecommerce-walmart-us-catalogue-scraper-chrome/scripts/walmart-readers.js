// Walmart US readers for the ECX scraper (Hershey confectionery profile). Location: ZIP 95829, shopping mode Shipping. Currency: USD.
// Every request runs in the run tab through ECX.get, so it carries the session's cookies and the browser's own headers.
// Walmart pages carry their data as JSON in <script id="__NEXT_DATA__">. Both readers read that JSON, not the page layout.
// Both readers stop the job (BLOCKED) when a page has no data (human check) or shows another location, shopping mode or currency.
window.WM_ZIP = '95829'; window.WM_INTENT = 'SHIPPING'; window.WM_CURRENCY = 'USD';
window.wmData = (d, where) => {
  const s = d.getElementById('__NEXT_DATA__');
  if (!s || /robot or human/i.test(d.title)) throw new Error('BLOCKED: no page data on ' + where + ' ("' + d.title + '"), probably the human check');
  return JSON.parse(s.textContent).props.pageProps.initialData || {};
};
window.wmCheckLocation = (loc, where) => {
  if (!loc || loc.postalCode !== WM_ZIP || loc.intent !== WM_INTENT)
    throw new Error('BLOCKED: ' + where + ' shows ZIP ' + (loc && loc.postalCode) + ' and mode ' + (loc && loc.intent) + ', not ZIP ' + WM_ZIP + ' and mode ' + WM_INTENT);
};
// Badge texts. flags: "Rollback", "Best seller", "10K+ bought since yesterday". groupsV2: delivery lines, "Low stock", "SNAP EBT eligible".
window.wmBadges = b => {
  const flags = [...new Set([...((b && b.flags) || []), ...((b && b.tags) || [])].map(f => f && f.text).filter(Boolean))];
  const lines = ((b && b.groupsV2) || []).flatMap(g => (g.members || []).map(m => (m.content || []).filter(c => c.type === 'TEXT' && c.value).map(c => c.value).join(' ').trim())).filter(Boolean);
  const PROMO = /rollback|clearance|reduced price|deal|price drop|save \$|% off|coupon/i;
  const sold = (flags.find(t => /bought/i.test(t)) || '').replace(/,.*$/, '');   // "5K+ bought since yesterday, try a subscription"
  return { sold, promotions: flags.filter(t => PROMO.test(t)), badges: flags.filter(t => !/bought/i.test(t) && !PROMO.test(t)),
           delivery: lines.filter(t => /delivery|shipping|pickup|arrives/i.test(t)).join(' | '), low: lines.some(t => /low stock/i.test(t)) };
};
window.listPage = async (q, page) => {
  const u = new URL(q.url, location.origin); if (page > 1) u.searchParams.set('page', page); else u.searchParams.delete('page');
  const init = wmData(ECX.doc(await ECX.get(u.href)), 'results page ' + page), sr = init.searchResult;
  wmCheckLocation(init.pageMetadata && init.pageMetadata.location, 'results page ' + page);
  if (!sr) throw new Error('BLOCKED: results page ' + page + ' has no search result');
  if (page === 1) {   // names in the Brand filter: the builder uses them to read the brand from tile names (Walmart tiles have no brand)
    const kb = ECX.state.meta.known_brands = ECX.state.meta.known_brands || [], st = [init.contentLayout];   // the filters are in contentLayout
    while (st.length) { const x = st.pop(); if (!x || typeof x !== 'object') continue;
      if (x.type === 'brand' && Array.isArray(x.values)) { x.values.forEach(v => { const b = v && v.name && v.name.trim(); if (b && !/^unbranded$/i.test(b) && !kb.includes(b)) kb.push(b); }); continue; }
      for (const v of Object.values(x)) if (v && typeof v === 'object') st.push(v); }
  }
  // The result tiles are in the GRID stacks, in page order. Walmart can split the grid into several GRID stacks with carousels
  // between them ("Explore related items", "Only at Walmart"). Carousels are SECONDARY_STACK and are not result tiles.
  // AdPlaceholder (video ads) and TileTakeOver (Walmart promotions) items are not products.
  const grids = (sr.itemStacks || []).filter(s => s.layoutEnum === 'GRID' && !(s.meta && s.meta.subType === 'SECONDARY_STACK'));
  const tiles = grids.flatMap(s => s.items || []).filter(i => i.__typename === 'Product' && i.usItemId).map(i => {
    const lines = (i.priceInfo && i.priceInfo.priceDetails && i.priceInfo.priceDetails.priceLines) || [];
    const line = (type, key) => { const l = lines.find(l => l.lineType === type); const v = l && (l.values || []).find(v => !key || v.key === key); return v ? v.value : null; };
    const bd = wmBadges(i.badges), cat = ((i.category && i.category.categoryPath) || '').split('/').filter(s => s && s !== 'Home Page');
    const shown = line('CURRENT_PRICE') || line('DISCOUNTED_PRICE') || line('OPTIONS_RANGE', 'LOW_PRICE');   // a tile with options shows "Options from"
    return {
      product_id: String(i.usItemId), url: 'https://www.walmart.com' + String(i.canonicalUrl || '/ip/' + i.usItemId).split('?')[0], name: i.name, brand: i.brand || null,
      price: shown != null ? ECX.num(shown) : (typeof i.price === 'number' && i.price > 0 ? i.price : ''),   // '': the tile shows no price original_price: ECX.num(line('COMPARISON', 'WAS_PRICE')),
      rating: i.averageRating || 0, review_count: i.numberOfReviews || 0,
      placement: i.isSponsoredFlag ? 'Sponsored' : 'Organic',
      sold_recent: bd.sold, sold_total: null,
      availability: bd.low ? 'Low stock' : (i.availabilityStatusDisplayValue || (i.availabilityStatusV2 && i.availabilityStatusV2.display) || ''), stock_qty: null,
      delivery: bd.delivery, ships_from: '',
      seller: i.sellerName || '', seller_type: i.sellerName ? (/^walmart(\.com)?$/i.test(i.sellerName) ? '1P' : '3P') : '',
      image: (i.imageInfo && i.imageInfo.thumbnailUrl) || i.image || null,
      promotions: bd.promotions, badges: bd.badges,
      unit_price: line('UNIT_PRICE') || '', category: cat.join(' > ')
    };
  });
  if (page === 1 && !tiles.length) throw new Error('BLOCKED: results page 1 has no tiles');
  const maxPage = (sr.paginationV2 && sr.paginationV2.maxPage) || 1;
  return { total: sr.aggregatedCount != null ? sr.aggregatedCount : (grids[0] && grids[0].count), tiles, hasMore: page < maxPage, pages: maxPage };
};

// Walmart tiles have no brand. wmFocus(hit) reads the brand from the start of the name (the longest Brand-filter or focus name that starts it),
// then asks ECX.focusGroup. Thus "CRUNCH Jingles" is Ferrero ("=Crunch"), and "Kirkland Trail Mix with M&M's" is not Mars.
window.wmBrand = name => {
  const n = ' ' + ECX.fold(name) + ' ', names = [...(ECX.state.meta.known_brands || []), ...Object.values(FOCUS.focus_brands).flat().map(e => e.split('|')[0].replace(/^=/, ''))];
  let best = null, len = 0;
  for (const b of names) { const f = ECX.fold(b); if (f && f.length > len && n.startsWith(' ' + f + ' ')) { best = b; len = f.length; } }
  return best;
};
window.wmFocus = h => ECX.focusGroup(h.brand ? h : Object.assign({}, h, { brand: wmBrand(h.name) }), FOCUS);

window.readProduct = async (d, html, item) => {
  const data = wmData(d, 'product page ' + item.id).data;
  if (!data || !data.product) throw new Error('product data missing: page did not load as a product page');
  const p = data.product, idml = data.idml || {}, rv = data.reviews || {}, pi = p.priceInfo || {};
  wmCheckLocation(p.location, 'product page ' + item.id);
  const cur = pi.currentPrice && pi.currentPrice.currencyUnit;
  if (cur && cur !== WM_CURRENCY) throw new Error('BLOCKED: currency is not ' + WM_CURRENCY + ' (' + cur + ')');
  const spec = n => { const s = (idml.specifications || []).find(s => s.name && s.name.toLowerCase() === n.toLowerCase()); return s ? s.value : null; };
  const bd = wmBadges(p.badges), codes = pi.priceDisplayCodes || {};
  const promotions = [...new Set([...bd.promotions, codes.rollback && 'Rollback', codes.clearance && 'Clearance', codes.reducedPrice && 'Reduced price'].filter(Boolean))];
  const seller = p.sellerDisplayName || p.sellerName || '', oneP = p.sellerType === 'INTERNAL' || /^walmart(\.com)?$/i.test(seller);
  const fulfil = oneP ? 'Walmart' : p.wfsEnabled ? 'Walmart (WFS)' : seller;
  const variants = (p.variantCriteria || []).flatMap(c => (c.variantList || []).map(v => v.name)).filter(Boolean);
  const strip = h => String(h || '').replace(/<[^>]*>/g, ' ').replace(/&[a-z#0-9]+;/gi, ' ').replace(/\s+/g, ' ').trim();
  const text = v => !v ? '' : typeof v === 'string' ? v : Array.isArray(v) ? v.map(text).filter(Boolean).join(' ') : Object.values(v).filter(x => typeof x === 'string' || typeof x === 'object').map(text).filter(Boolean).join(' ');
  const avail = (p.availabilityStatusV2 && p.availabilityStatusV2.display) || ({ IN_STOCK: 'In stock', OUT_OF_STOCK: 'Out of stock' }[p.availabilityStatus] || p.availabilityStatus || '');
  return {
    product_id: item.id, url: item.url, name: p.name, brand: p.brand || null, currency: WM_CURRENCY,
    price: pi.currentPrice ? pi.currentPrice.price : null, original_price: pi.wasPrice ? pi.wasPrice.price : null,
    unit_price: pi.unitPrice ? pi.unitPrice.priceString : '',
    rating: rv.averageOverallRating != null ? rv.averageOverallRating : (p.averageRating || 0), review_count: rv.totalReviewCount != null ? rv.totalReviewCount : (p.numberOfReviews || 0),
    sold_recent: bd.sold, availability: bd.low ? 'Low stock' : avail, stock_qty: null,
    delivery: (p.fulfillmentLabel || []).map(x => x && x.message).filter(Boolean).join(' | '), ships_from: fulfil,
    promotions, badges: bd.badges,
    size: spec('Size') || spec('Net content statement') || spec('Count') || spec('Count per pack') || null,
    variant_names: variants,
    category: ((p.category && p.category.path) || []).map(c => c.name).filter(Boolean).join(' > '),
    seller, seller_type: seller ? (oneP ? '1P' : '3P') : '', fulfilment: fulfil,
    variant_count: Object.keys(p.variantsMap || {}).length || 1,
    image_count: ((p.imageInfo && p.imageInfo.allImages) || []).length, video_count: (idml.videos || []).length,
    enhanced: !!idml.hasMarketingDescription,
    desc_chars: strip(idml.longDescription).length,
    review_summary: text(rv.reviewSummary) || text(rv.bulletReviewSummary) || null
  };
};
'readers loaded'
