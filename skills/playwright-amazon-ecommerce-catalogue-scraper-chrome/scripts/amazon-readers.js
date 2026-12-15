// Amazon US readers for the ECX scraper (Henkel hair care profile). Delivery: Israel. Currency: ILS.
// Every request runs in the tab of its lane through ECX.get, so it carries the session's cookies and the browser's own headers.
// Both readers stop the job (BLOCKED) when a page shows another delivery location or currency: the session was reset.
window.ECX_SHIP_TO = 'Israel'; window.ECX_CURRENCY = 'ILS';
window.checkSession = d => {
  const loc = ECX.txt(d.querySelector('#glow-ingress-line2'));
  if (loc && !loc.toLowerCase().includes(ECX_SHIP_TO.toLowerCase())) throw new Error('BLOCKED: delivery location is not ' + ECX_SHIP_TO + ' ("' + loc + '")'); };
window.listPage = async (q, page) => {
  const u = new URL(q.url, location.origin); if (page > 1) u.searchParams.set('page', page); else u.searchParams.delete('page');
  const html = await ECX.get(u.href), d = ECX.doc(html); checkSession(d);
  if (page === 1) {   // names in the Brands filter: the builder uses them to read the brand from tile names (most tiles have no brand line)
    const kb = ECX.state.meta.known_brands = ECX.state.meta.known_brands || [];
    d.querySelectorAll('#brandsRefinements li, ul[aria-labelledby="p_123-title"] li, ul[aria-labelledby="p_89-title"] li').forEach(li => {
      const b = ECX.txt(li.querySelector('.a-size-base.a-color-base') || li); if (b && !/^see (more|less)$/i.test(b) && !kb.includes(b)) kb.push(b); });
  }
  const unitRe = /\(\s*([A-Z]{3}\s?[\d.,]+)\s*(?:[A-Z]{3}\s?[\d.,]+)?\s*\/\s*([^)]+?)\s*\)/;
  const promoRe = /(Save [\d.,%A-Z ]{1,20}? on \d+ select item(?:\(s\)|s)?|Save [\d.,%A-Z ]{1,20}? with coupon|Buy \d+,? get [^|]{1,20}?(?:free|off)|Extra [\d.,%A-Z ]{1,20}? off)/gi;
  const tiles = [...d.querySelectorAll('[data-component-type="s-search-result"][data-asin]')].filter(t => t.dataset.asin).map(t => {
    // Title block: brand-search results (for example "Olaplex", "K18") show the brand in its own h2 above the title h2. Other tiles have only the
    // title h2. Some tiles have more h2s outside the title block (sustainability badges such as "Cradle to Cradle Certified").
    const asin = t.dataset.asin, tr = t.querySelector('[data-cy="title-recipe"]'), h2s = tr ? tr.querySelectorAll('h2') : [t.querySelector('h2')], h2 = h2s[h2s.length - 1], txt = ECX.txt(t);
    const aria = [...t.querySelectorAll('[aria-label]')].map(e => e.getAttribute('aria-label') || '');
    const spons = t.classList.contains('AdHolder') || /^Sponsored/i.test((h2 && h2.getAttribute('aria-label')) || '') || !!t.querySelector('.puis-sponsored-label-text');
    const r = aria.find(a => /out of 5 stars/.test(a)), rc = aria.find(a => /^[\d,]+ ratings?$/.test(a));
    const price = t.querySelector('.a-price:not([data-a-strike="true"]) .a-offscreen'), strike = t.querySelector('.a-price[data-a-strike="true"] .a-offscreen');
    const unit = txt.match(unitRe), sold = txt.match(/([\d.,]+[KM]?\+? bought in past month)/i), low = txt.match(/Only (\d+) left in stock/i);
    const badgeTexts = [...new Set([...[...t.querySelectorAll('[data-component-type="s-status-badge-component"]')].map(e => ECX.txt(e)), ...(txt.match(/Allure Winner|#\d+ Best Seller|Overall Pick|Limited time deal|Black Friday Deal/gi) || [])].filter(Boolean))];
    const recipe = ECX.txt(t.querySelector('[data-cy="price-recipe"]'));
    const promos = [...new Set([...(recipe.match(promoRe) || []), ...badgeTexts.filter(b => /deal|sale|off\b/i.test(b))].map(s => s.trim()))];
    const img = t.querySelector('img.s-image');
    return {
      product_id: asin, url: 'https://www.amazon.com/dp/' + asin, name: ECX.txt(h2), brand: h2s.length > 1 ? ECX.txt(h2s[0]) : null,
      price: price ? ECX.num(price.textContent) : null, original_price: strike ? ECX.num(strike.textContent) : null,
      rating: r ? ECX.num(r) : 0, review_count: rc ? ECX.num(rc) : 0,
      placement: spons ? 'Sponsored' : 'Organic',
      sold_recent: sold ? sold[1] : '', sold_total: null,
      availability: low ? low[0] : '', stock_qty: low ? +low[1] : null,   // tiles show stock only when low, and never ships-from
      delivery: ECX.txt(t.querySelector('[data-cy="delivery-recipe"]')), ships_from: '',
      image: img ? img.getAttribute('src') : null,
      promotions: promos, badges: badgeTexts.filter(b => !/deal|sale|off\b/i.test(b)),
      unit_price: unit ? unit[1] + '/' + unit[2] : ''
    };
  });
  if (page === 1 && !tiles.length) throw new Error('BLOCKED: results page 1 has no tiles (' + d.title + ')');
  const info = ECX.txt(d.querySelector('[data-component-type="s-result-info-bar"]'));
  const tm = info.match(/of (?:over )?([\d,]+) results/i);
  return { total: tm ? ECX.num(tm[1]) : null, tiles, hasMore: !!d.querySelector('.s-pagination-next:not(.s-pagination-disabled)') };
};

window.readProduct = async (d, html, item) => {
  const q = s => d.querySelector(s), tx = s => ECX.txt(q(s));
  checkSession(d);
  if (!q('#productTitle')) throw new Error('product title missing: page did not load as a product page');
  const attrs = {};
  const put = (k, v) => { k = (k || '').replace(/\s*:\s*$/, '').trim(); if (k && v && !(k in attrs)) attrs[k] = v; };
  d.querySelectorAll('table.prodDetTable tr').forEach(r => put(ECX.txt(r.querySelector('th')), ECX.txt(r.querySelector('td'))));
  d.querySelectorAll('tr[class*="po-"]').forEach(r => put(ECX.txt(r.querySelector('td')), ECX.txt(r.querySelector('.po-break-word') || r.querySelector('td:last-child'))));
  d.querySelectorAll('#detailBullets_feature_div li').forEach(li => { const m = ECX.txt(li).match(/^([^:]+?)\s*:\s*(.+)$/); if (m) put(m[1], m[2]); });
  const attr = (...ks) => { for (const k of ks) { const f = Object.keys(attrs).find(a => a.toLowerCase() === k.toLowerCase()); if (f) return attrs[f]; } return null; };

  const by = tx('#bylineInfo');
  const brand = (by.match(/^Visit the (.+?) Store$/i) || by.match(/^Brand:\s*(.+)$/i) || [])[1] || attr('Brand', 'Brand Name') || null;

  const pop = q('#acrPopover'), rating = pop ? ECX.num((pop.getAttribute('title') || ECX.txt(pop)).match(/[\d.]+/)) : 0;
  const review_count = pop ? (ECX.num(tx('#acrCustomerReviewText')) || 0) : 0;

  const core = '#corePriceDisplay_desktop_feature_div, #corePrice_feature_div';
  const firstText = sel => [...d.querySelectorAll(sel)].find(e => /\d/.test(e.textContent || ''));
  const pEl = firstText('#corePriceDisplay_desktop_feature_div .priceToPay .a-offscreen, #corePriceDisplay_desktop_feature_div .apexPriceToPay .a-offscreen, #corePrice_feature_div .a-price .a-offscreen');
  const bEl = firstText('#corePriceDisplay_desktop_feature_div .basisPrice .a-offscreen, #corePriceDisplay_desktop_feature_div .a-price[data-a-strike="true"] .a-offscreen');
  // Currency guard: Amazon once reset the display currency to USD mid-run. Stop the job rather than mix currencies.
  const cur = (document.cookie.match(/i18n-prefs=(\w+)/) || [])[1];
  if ((cur && cur !== ECX_CURRENCY) || (pEl && !pEl.textContent.includes(ECX_CURRENCY))) throw new Error('BLOCKED: currency is not ' + ECX_CURRENCY + ' (cookie ' + cur + ', price "' + (pEl ? pEl.textContent.trim() : '') + '")');
  const unitM = ECX.txt(q(core)).match(/\(\s*([A-Z]{3}\s?[\d.,]+)\s*(?:[A-Z]{3}\s?[\d.,]+)?\s*\/\s*([^)]+?)\s*\)/);

  const buybox = tx('#buybox') || tx('#desktop_buybox');
  const availability = tx('#availability') || tx('#outOfStock') || tx('#exports_desktop_undeliverable_buybox')
    || (/See All Buying Options/i.test(buybox) ? 'No featured offer for this delivery location (See All Buying Options)' : '');
  const low = availability.match(/Only (\d+) left/i);
  const delivery = (tx('#mir-layout-DELIVERY_BLOCK') || tx('#deliveryBlockMessage') || '').replace(/\s+Or fastest/i, ' | Or fastest');
  const feat = n => ECX.txt(d.querySelector('[offer-display-feature-name="desktop-' + n + '"] .offer-display-feature-text-message') || d.querySelector('[offer-display-feature-name="desktop-' + n + '"] .offer-display-feature-text'));
  let seller = feat('merchant-info') || tx('#merchantInfoFeature_feature_div .offer-display-feature-text') || '';
  let shipsFrom = feat('fulfiller-info') || tx('#fulfillerInfoFeature_feature_div .offer-display-feature-text') || '';
  if (!shipsFrom && seller && /Shipper\s*\/\s*Seller/i.test([...d.querySelectorAll('[offer-display-feature-name="desktop-merchant-info"]')].map(e => ECX.txt(e)).join(' '))) shipsFrom = seller;
  const mi = tx('#merchant-info');
  if (!seller && /sold by/i.test(mi)) { seller = (mi.match(/sold by\s+(.+?)(?:\.|$)/i) || [])[1] || ''; if (/ships from and sold by/i.test(mi)) shipsFrom = seller; }

  const deal = tx('#dealBadge_feature_div').split(/NO_OF_/)[0].trim();
  const coupon = (ECX.txt(q('#promoPriceBlockMessage_feature_div')) + ' ' + ECX.txt(q('#couponBadgeRegularVpc'))).match(/(Save [^.|]{1,40}?with coupon|Apply [^.|]{1,30}?coupon|[\d.,]+% off coupon applied)/i);
  const multi = (ECX.txt(q('#applicablePromotionList_feature_div')) + ' ' + ECX.txt(q('#promoPriceBlockMessage_feature_div'))).match(/(Buy \d+,? get [^.|]{1,20}?(?:free|off)|Save [\d.,%A-Z ]{1,20}? on \d+ select item(?:\(s\)|s)?)/gi) || [];
  const promotions = [...new Set([deal, coupon && coupon[1], ...multi].filter(Boolean))];
  const badges = [];
  if (/Amazon's\s*Choice/i.test(tx('#acBadge_feature_div'))) badges.push("Amazon's Choice");
  const bs = tx('#zeitgeistBadge_feature_div').match(/#\d+ Best Seller/i); if (bs) badges.push(bs[0]);

  const ci = html.indexOf("'colorImages'"), cj = ci >= 0 ? html.indexOf("'colorToAsin'", ci) : -1;
  const image_count = ci >= 0 ? (html.slice(ci, cj > ci ? cj : ci + 300000).match(/"large":/g) || []).length : d.querySelectorAll('#altImages li.imageThumbnail').length;
  const vi = html.indexOf("'videos': A.$.parseJSON('"), vj = vi >= 0 ? html.indexOf("')", vi) : -1;
  const galleryVideos = vi >= 0 ? (html.slice(vi, vj > vi ? vj : vi + 200000).match(/"groupType":"IB_G1"/g) || []).length : 0;
  const aplusVideos = d.querySelectorAll('#aplus video, #aplus [data-video-url], #aplus .video-module, #aplus [class*="aplus-video"]').length;
  const dims = ECX.json(html, '"dimensionValuesDisplayData"');
  const enhancedChars = ECX.txt(q('#aplus')).length + ECX.txt(q('#aplusBrandStory_feature_div')).length;

  const summary = ECX.txt(q('[data-testid="overall-summary"]'));
  let pos = 0, neg = 0, counted = false;
  d.querySelectorAll('[data-testid^="bottomsheet-content-"]').forEach(b => { const t = ECX.txt(b), p = t.match(/([\d,]+)\s+positive/i), n = t.match(/([\d,]+)\s+negative/i); if (p || n) { counted = true; pos += p ? ECX.num(p[1]) : 0; neg += n ? ECX.num(n[1]) : 0; } });
  if (!counted) [...d.querySelectorAll('[aria-label]')].map(e => e.getAttribute('aria-label')).forEach(a => { const m = (a || '').match(/^(Positive|Negative|Mixed) aspect, .+?, ([\d,]+) mentions?/i); if (m) { const n = ECX.num(m[2]); if (/^p/i.test(m[1])) pos += n; else if (/^n/i.test(m[1])) neg += n; else { pos += n / 2; neg += n / 2; } } });
  const share = pos + neg ? pos / (pos + neg) : null;
  const sentiment = summary && share != null ? (share >= 0.7 ? 'Positive' : share <= 0.4 ? 'Negative' : 'Mixed') : null;

  return {
    product_id: item.id, url: item.url, name: tx('#productTitle'), brand, currency: ECX_CURRENCY,
    price: pEl ? ECX.num(pEl.textContent) : null, original_price: bEl ? ECX.num(bEl.textContent) : null,
    unit_price: unitM ? unitM[1] + '/' + unitM[2] : '',
    rating, review_count, sold_recent: tx('#social-proofing-faceout-title-tk_bought') || '',
    availability, stock_qty: low ? +low[1] : null, delivery, ships_from: shipsFrom,
    promotions, badges,
    size: attr('Volume', 'Liquid Volume', 'Item Volume', 'Net Quantity', 'Net Content Volume', 'Size', 'Item Weight'),
    variant_names: dims ? Object.values(dims).map(v => [].concat(v).join(' / ')) : [],
    category: [...d.querySelectorAll('#wayfinding-breadcrumbs_feature_div li a')].map(a => ECX.txt(a)).filter(Boolean).join(' > '),
    seller, seller_type: seller ? (/^amazon(\.com)?\b/i.test(seller) ? '1P' : '3P') : '', fulfilment: shipsFrom,
    variant_count: dims ? Object.keys(dims).length : 1,
    image_count, video_count: galleryVideos + aplusVideos, enhanced: enhancedChars > 0,
    desc_chars: ECX.txt(q('#productDescription')).length,
    review_summary: summary, review_sentiment: sentiment, sentiment_source: sentiment ? 'Site AI overview' : null
  };
};
'readers loaded'
