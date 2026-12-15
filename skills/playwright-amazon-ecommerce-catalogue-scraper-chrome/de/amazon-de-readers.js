// Amazon.de readers for the ECX engine: German pages, EUR, delivery to DE_ZIP (run.py sets it).
// listPage and readTiles read a results page, readDetail reads a product page. Based on ../scripts/amazon-readers.js: every reader value has the same meaning as there.
// The readers stop the job (BLOCKED) when a page is not a store page, or shows another ZIP code, language or currency.
window.DE_ZIP = '10115';
window.checkSession = d => {
  if (!d.querySelector('#twotabsearchtextbox')) throw new Error('BLOCKED: not a store page (' + d.title + ')');
  const loc = ECX.txt(d.querySelector('#glow-ingress-line2')), lang = d.documentElement.lang, cur = (document.cookie.match(/i18n-prefs=(\w+)/) || [])[1];
  if (!loc.includes(DE_ZIP)) throw new Error('BLOCKED: delivery location is not ' + DE_ZIP + ' ("' + loc + '")');
  if (!/^de/i.test(lang)) throw new Error('BLOCKED: page language is ' + lang);
  if (cur && cur !== 'EUR') throw new Error('BLOCKED: currency is ' + cur); };
window.DE_UNIT = /\(\s*([\d.,]+\s?€)\s*(?:[\d.,]+\s?€)?\s*\/\s*([^)]+?)\s*\)/;
window.DE_PROMO = /(Spare [\d.,]+\s?[%€] bei \d+ ausgewählten Artikeln|Spare [\d.,]+\s?[%€] (?:mit|beim) [^|.]{1,30}?(?:gutschein|coupon|Spar-Abo)|[\d.,]+\s?[%€] (?:Rabatt)?(?:gutschein|coupon)|Kaufe? \d+,? (?:erhalte|zahle|spare) [^|.]{1,25}|Bis zu [\d.,]+\s?% Rabatt|Mehr kaufen, mehr sparen)/gi;
window.DE_DEAL = /angebot|deal|rabatt|sale|-\s?\d+\s?%/i;

window.listPage = async (q, page) => {
  const u = new URL(q.url, location.origin); if (page > 1) u.searchParams.set('page', page); else u.searchParams.delete('page');
  const d = ECX.doc(await ECX.get(u.href)); checkSession(d);
  if (page === 1) { const kb = ECX.state.meta.known_brands = ECX.state.meta.known_brands || [];   // names in the brand filter ("Marken")
    d.querySelectorAll('#brandsRefinements li').forEach(li => { const b = ECX.txt(li.querySelector('.a-size-base.a-color-base') || li); if (b && !/^(mehr|weniger|weitere|marken)/i.test(b) && !kb.includes(b)) kb.push(b); }); }
  const tiles = readTiles(d);
  if (page === 1 && !tiles.length) throw new Error('BLOCKED: results page 1 has no tiles (' + d.title + ')');
  const info = ECX.txt(d.querySelector('[data-component-type="s-result-info-bar"]')), tm = info.match(/([\d.]+) Ergebnis/i);   // '1-48 von 241 Ergebnissen', or '27 Ergebnisse' when there is one page
  const nums = [...d.querySelectorAll('.s-pagination-strip .s-pagination-item')].map(e => +ECX.txt(e)).filter(Boolean);
  return { total: tm ? ECX.num(tm[1]) : null, info: info.slice(0, 90), pages: Math.max(1, ...nums), tiles, hasMore: !!d.querySelector('.s-pagination-next:not(.s-pagination-disabled)') };
};
window.readTiles = d => [...d.querySelectorAll('[data-component-type="s-search-result"][data-asin]')].filter(t => t.dataset.asin).map(t => {
  const asin = t.dataset.asin, tr = t.querySelector('[data-cy="title-recipe"]'), h2s = tr ? tr.querySelectorAll('h2') : [t.querySelector('h2')], h2 = h2s[h2s.length - 1];
  const aria = [...t.querySelectorAll('[aria-label]')].map(e => e.getAttribute('aria-label') || '');
  const spons = t.classList.contains('AdHolder') || /^Gesponsert/i.test((h2 && h2.getAttribute('aria-label')) || '') || !!t.querySelector('.puis-sponsored-label-text');
  const r = aria.find(a => /von 5 Sternen/.test(a)), rc = aria.find(a => /^[\d.]+ Bewertung(en)?$/.test(a));
  const price = t.querySelector('.a-price:not([data-a-strike="true"]) .a-offscreen'), strike = t.querySelector('.a-price[data-a-strike="true"] .a-offscreen');
  const recipe = ECX.txt(t.querySelector('[data-cy="price-recipe"]')), unit = recipe.match(DE_UNIT);
  const sold = ECX.txt(t.querySelector('[data-cy="reviews-block"]')).match(/(?:^|[)\s])((?:[\d.,]+\s?(?:Tsd\.?|Mio\.?)?)\+? Mal im letzten Monat gekauft)/i);
  const deliv = ECX.txt(t.querySelector('[data-cy="delivery-recipe"]')), low = ECX.txt(t).match(/Nur noch (\d+) (?:Stück )?auf Lager/i);
  const labels = [...new Set([...t.querySelectorAll('[data-component-type="s-status-badge-component"], .a-badge')].map(e => ECX.txt(e).replace(/^(Amazons Tipp).*$/i, '$1')).filter(b => b && !/im Einkaufswagen$|^Endet in/i.test(b)))].filter((b, i, a) => !a.some((c, j) => j !== i && c.includes(b) && c.length > b.length));
  // No seller has the featured offer: the tile shows 'Keine hervorgehobenen Angebote verfügbar 3,49 € (2 neue Artikel)' in place of a price
  const full = ECX.txt(t), nf = /Keine hervorgehobenen Angebote verfügbar/i.test(full), of = full.match(/([\d.,]+)\s?€\s?\((\d+) [^)]{0,30}(?:Artikel|Angebote?)\)/i);
  const img = t.querySelector('img.s-image');
  return {
    product_id: asin, url: 'https://www.amazon.de/dp/' + asin, name: ECX.txt(h2), brand: h2s.length > 1 ? ECX.txt(h2s[0]) : null,
    price: price ? ECX.num(price.textContent) : '', original_price: strike ? ECX.num(strike.textContent) : null,
    rating: r ? ECX.num(r) : 0, review_count: rc ? ECX.num(rc) : 0, placement: spons ? 'Sponsored' : 'Organic',
    sold_recent: sold ? sold[1].trim() : '', sold_total: null,
    availability: low ? low[0] : nf && !price ? 'Keine hervorgehobenen Angebote verfügbar' : /derzeit nicht verfügbar/i.test(ECX.txt(t)) ? 'Derzeit nicht verfügbar' : '', stock_qty: low ? +low[1] : null,
    delivery: deliv.replace(/Nur noch \d+ (?:Stück )?auf Lager.*$/i, '').replace(/(Erstbestellung|Amazon)(?=[A-ZÄÖÜ])/g, '$1 | ').trim(), ships_from: '', image: img ? img.getAttribute('src') : null,
    promotions: [...new Set([...(recipe.match(DE_PROMO) || []).map(s => s.trim()), ...labels.filter(b => DE_DEAL.test(b))])], badges: labels.filter(b => !DE_DEAL.test(b)),
    unit_price: unit ? unit[1] + '/' + unit[2] : '',
    offer_low: !price && of ? ECX.num(of[1]) : '', offer_count: !price && of ? +of[2] : '', reader: 2
  };
});

window.readProduct = async (d, html, item) => {
  const q = s => d.querySelector(s), tx = s => ECX.txt(q(s));
  checkSession(d);
  if (!q('#productTitle')) throw new Error('product title missing: page did not load as a product page');
  const attrs = {}, put = (k, v) => { k = (k || '').replace(/\s*:\s*$/, '').trim(); if (k && v && !(k in attrs)) attrs[k] = v; };
  d.querySelectorAll('table.prodDetTable tr').forEach(r => put(ECX.txt(r.querySelector('th')), ECX.txt(r.querySelector('td'))));
  d.querySelectorAll('tr[class*="po-"]').forEach(r => put(ECX.txt(r.querySelector('td')), ECX.txt(r.querySelector('.po-break-word') || r.querySelector('td:last-child'))));
  d.querySelectorAll('#detailBullets_feature_div li').forEach(li => { const m = ECX.txt(li).match(/^([^:]+?)\s*:\s*(.+)$/); if (m) put(m[1], m[2]); });
  const attr = (...ks) => { for (const k of ks) { const f = Object.keys(attrs).find(a => a.toLowerCase() === k.toLowerCase()); if (f) return attrs[f]; } return null; };
  const by = tx('#bylineInfo');
  const brand = (by.match(/^Besuche(?:n Sie)? den (.+?)[- ]Store$/i) || by.match(/^Marke:\s*(.+)$/i) || [])[1] || attr('Markenname', 'Marke') || null;
  const pop = q('#acrPopover'), rating = pop ? ECX.num((pop.getAttribute('title') || ECX.txt(pop)).match(/[\d.,]+/)) : 0;
  const core = '#corePriceDisplay_desktop_feature_div, #corePrice_feature_div', firstText = s => [...d.querySelectorAll(s)].find(e => /\d/.test(e.textContent || ''));
  const pEl = firstText('#corePriceDisplay_desktop_feature_div .priceToPay .a-offscreen, #corePriceDisplay_desktop_feature_div .apexPriceToPay .a-offscreen') || firstText('#corePriceDisplay_desktop_feature_div .priceToPay, #corePriceDisplay_desktop_feature_div .apexPriceToPay') || firstText('#corePrice_feature_div .a-price .a-offscreen');
  // The page can hold a second price block for the Spar-Abo. Its struck-through 'Einmaliger Preis' is not an earlier price, so look only in the block of the main price.
  const pBox = pEl && pEl.closest('#corePriceDisplay_desktop_feature_div'), basis = pBox && [...pBox.querySelectorAll('.basisPrice')].find(e => /\d/.test(e.textContent) && !/Einmalig/i.test(e.textContent));
  const bEl = basis && (basis.querySelector('.a-offscreen') && [...basis.querySelectorAll('.a-price .a-offscreen')][0] || basis);
  if (pEl && !pEl.textContent.includes('€')) throw new Error('BLOCKED: price is not in EUR ("' + pEl.textContent.trim() + '")');
  const unit = ECX.txt(q(core)).match(DE_UNIT);
  const buybox = tx('#buybox') || tx('#desktop_buybox');
  const availability = (tx('#availability') || tx('#outOfStock') || tx('#exports_desktop_undeliverable_buybox') || (/Alle Kaufoptionen|Alle Angebote/i.test(buybox) ? 'Kein hervorgehobenes Angebot (Alle Kaufoptionen)' : '')).slice(0, 200);
  const low = availability.match(/Nur noch (\d+)/i);
  const delivery = (tx('#mir-layout-DELIVERY_BLOCK') || tx('#deliveryBlockMessage')).replace(/\s*Details\b/g, '').replace(/\s+(Oder schnellste)/i, ' | $1').trim();
  const feat = n => ECX.txt(d.querySelector('[offer-display-feature-name="desktop-' + n + '"] .offer-display-feature-text-message') || d.querySelector('[offer-display-feature-name="desktop-' + n + '"] .offer-display-feature-text'));
  let seller = feat('merchant-info') || tx('#sellerProfileTriggerId'), shipsFrom = feat('fulfiller-info');
  if (!shipsFrom && seller && /Versender\s*\/\s*Verkäufer/i.test([...d.querySelectorAll('[offer-display-feature-name="desktop-merchant-info"]')].map(e => ECX.txt(e)).join(' '))) shipsFrom = seller;
  const promoText = ['#promoPriceBlockMessage_feature_div', '#couponBadgeRegularVpc', '#applicablePromotionList_feature_div'].map(tx).join(' | ');
  const deal = tx('#dealBadge_feature_div').split(/NO_OF_/)[0].trim(), promotions = [...new Set([deal, ...(promoText.match(DE_PROMO) || []).map(s => s.trim())].filter(Boolean))];
  const badges = []; if (/Amazons\s*Tipp/i.test(tx('#acBadge_feature_div'))) badges.push('Amazons Tipp');
  const bs = tx('#zeitgeistBadge_feature_div').match(/(?:Nr\.|#)\s?\d+ Bestseller|Bestseller Nr\.\s?\d+|Bestseller/i); if (bs) badges.push(bs[0]);
  const ci = html.indexOf("'colorImages'"), cj = ci >= 0 ? html.indexOf("'colorToAsin'", ci) : -1;
  const image_count = ci >= 0 ? (html.slice(ci, cj > ci ? cj : ci + 300000).match(/"large":/g) || []).length : d.querySelectorAll('#altImages li.imageThumbnail').length;
  const vi = html.indexOf("'videos': A.$.parseJSON('"), vj = vi >= 0 ? html.indexOf("')", vi) : -1;
  const galleryVideos = vi >= 0 ? (html.slice(vi, vj > vi ? vj : vi + 200000).match(/"groupType":"IB_G1"/g) || []).length : 0;
  const aplusVideos = d.querySelectorAll('#aplus video, #aplus [data-video-url], #aplus .video-module, #aplus [class*="aplus-video"]').length;
  const dims = ECX.json(html, '"dimensionValuesDisplayData"'), enhancedChars = tx('#aplus').length + tx('#aplusBrandStory_feature_div').length;
  const summary = tx('[data-testid="overall-summary"]'); let pos = 0, neg = 0, counted = false;
  d.querySelectorAll('[data-testid^="bottomsheet-content-"]').forEach(b => { const t = ECX.txt(b), p = t.match(/([\d.]+)\s+positiv/i), n = t.match(/([\d.]+)\s+negativ/i); if (p || n) { counted = true; pos += p ? ECX.num(p[1]) : 0; neg += n ? ECX.num(n[1]) : 0; } });
  const share = counted && pos + neg ? pos / (pos + neg) : null, sentiment = summary && share != null ? (share >= 0.7 ? 'Positive' : share <= 0.4 ? 'Negative' : 'Mixed') : null;
  const sold = tx('#social-proofing-faceout-title-tk_bought').match(/^([\d.,]+\s?(?:Tsd\.?|Mio\.?)?\+?)/i);
  return {
    product_id: item.id, url: item.url, name: tx('#productTitle'), brand, currency: 'EUR',
    price: pEl ? ECX.num(pEl.textContent) : '', original_price: bEl ? ECX.num(bEl.textContent) : null, unit_price: unit ? unit[1] + '/' + unit[2] : '',
    rating, review_count: pop ? (ECX.num(tx('#acrCustomerReviewText').replace(/[()]/g, '')) || 0) : 0, sold_recent: sold ? sold[1].trim() + ' Mal im letzten Monat gekauft' : '',
    availability, stock_qty: low ? +low[1] : null, delivery, ships_from: shipsFrom, promotions, badges,
    size: attr('Größe', 'Volumen', 'Artikelvolumen', 'Nettofüllmenge', 'Paketgröße - Name'),
    variant_names: dims ? Object.values(dims).map(v => [].concat(v).join(' / ')) : [],
    category: [...d.querySelectorAll('#wayfinding-breadcrumbs_feature_div li a')].map(a => ECX.txt(a)).filter(Boolean).join(' > '),
    seller, seller_type: seller ? (/^amazon(\.de| EU| Fresh)?\b/i.test(seller) ? '1P' : '3P') : '', fulfilment: shipsFrom,
    variant_count: dims ? Object.keys(dims).length : 1, image_count, video_count: galleryVideos + aplusVideos, enhanced: enhancedChars > 0, desc_chars: tx('#productDescription').length,
    gtin: attr('Global Trade Identification Number', 'GTIN', 'EAN', 'UPC'), origin: attr('Ursprungsland', 'Herkunftsland'),
    review_summary: summary, review_sentiment: sentiment, sentiment_source: sentiment ? 'Site AI overview' : null
  };
};

// Detailed level: the fields of readProduct plus content, review and raw fields. finish.py turns the raw fields into workbook columns.
window.readDetail = async (d, html, item) => {
  const rec = await readProduct(d, html, item), txt = s => ECX.txt(d.querySelector(s)), all = s => [...d.querySelectorAll(s)];
  const attrs = [], add = (k, v) => { k = (k || '').replace(/\s*:\s*$/, '').trim(); if (k && v && !attrs.some(a => a[0] === k && a[1] === v)) attrs.push([k, v.slice(0, 600)]); };
  all('table.prodDetTable tr').forEach(r => add(ECX.txt(r.querySelector('th')), ECX.txt(r.querySelector('td'))));
  all('tr[class*="po-"]').forEach(r => add(ECX.txt(r.querySelector('td')), ECX.txt(r.querySelector('td:last-child'))));
  all('#detailBullets_feature_div li').forEach(li => { const m = ECX.txt(li).match(/^([^:]+?)\s*:\s*(.+)$/); if (m) add(m[1], m[2]); });
  const bullets = [...new Set(all('#feature-bullets li, #productFactsDesktopExpander li').filter(e => !e.closest('.aok-hidden')).map(e => ECX.txt(e)).filter(t => t && !/^(Mehr|Weniger) anzeigen$/i.test(t)))];
  const stars = [0, 0, 0, 0, 0]; let hist = false;
  all('#histogramTable [aria-label]').forEach(e => { const m = e.getAttribute('aria-label').match(/(\d+) Prozent der Bewertungen haben (\d) Stern/); if (m) { stars[5 - m[2]] = +m[1]; hist = true; } });
  const aspects = all('[data-testid^="bottomsheet-content-"]').map(b => { const m = ECX.txt(b.querySelector('[data-testid="mentions-inline"]') || b).match(/erwähnen (.+?), ([\d.]+) positiv, ([\d.]+) negativ/); return m ? [m[1], ECX.num(m[2]), ECX.num(m[3])] : null; }).filter(Boolean);
  const aplus = txt('#aplus'), story = txt('#aplusBrandStory_feature_div');
  const imgs = all('#aplus img, #aplusBrandStory_feature_div img').filter(i => !i.closest('noscript')).map(i => i.getAttribute('data-src') || i.getAttribute('src') || '').filter(u => u && !/grey-pixel|transparent-pixel|^data:/.test(u));
  const vi = html.indexOf("'videos': A.$.parseJSON('"), vraw = vi < 0 ? '' : html.slice(vi + 25, html.indexOf("')", vi)), groups = {};
  (vraw.match(/"groupType":"[^"]*"/g) || []).forEach(g => { groups[g.slice(13, -1)] = (groups[g.slice(13, -1)] || 0) + 1; });
  const offers = (txt('#dynamic-aod-ingress-box') || txt('#olpLinkWidget_feature_div')).match(/([\d.]+) Option/);
  return { ...rec, detail: 1, read_at: new Date().toISOString(), asin_shown: (d.querySelector('#ASIN') || {}).value || '',
    other_sellers: offers ? ECX.num(offers[1]) : rec.price === '' ? null : 0, rating_breakdown: hist ? stars : '', aspects,
    enhanced_type: [aplus && (d.querySelector('#aplus .aplus-premium') ? 'Premium A+' : 'A+ content'), story && 'Brand story'].filter(Boolean), enhanced_images: new Set(imgs).size, enhanced_chars: aplus.length + story.length,
    bullet_count: bullets.length, bullets, description: txt('#productDescription').slice(0, 6000), attrs, ingredients: txt('#nic-ingredients-content').slice(0, 2500), nutrition: txt('#nutritionalInfoAndIngredients_feature_div').slice(0, 2500),
    video_groups: groups, video_raw: vraw.length > 2 ? vraw.slice(0, 1500) : '', related_videos: txt('#vse-related-videos').slice(0, 200), buybox: txt('#buybox').slice(0, 500) };
};
'amazon.de readers loaded'
