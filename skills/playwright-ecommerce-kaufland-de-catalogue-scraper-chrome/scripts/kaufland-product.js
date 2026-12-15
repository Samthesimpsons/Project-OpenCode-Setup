// Kaufland.de product-page reader for the ECX engine: readProduct(doc, html, {id, url}) -> one detail record. Load it after kaufland-reader.js.
// It reads the page HTML and the three small requests that the page itself makes: rich content, review summary and star counts.
// The star request also returns one review. The reader keeps only the star counts: never store review texts or names.
// "" or 0 = the page shows nothing. null = not collected.
(() => {
  const PREFIX = 'window["APP_SHELL_SSR_STATE_@mf\\u002Fpdp-frontend', wait = ms => new Promise(r => setTimeout(r, ms));
  const api = async path => { await wait(800 + 700 * Math.random()); return JSON.parse(await ECX.get('https://www.kaufland.de/api/' + path) || '{}'); };   // HTTP 204 (no text) = Kaufland has no data
  const text = html => { const e = ECX.doc((html || '').replace(/<(br|\/p|\/div|\/h\d|\/li|\/ul|\/tr)\b[^>]*>/gi, m => '\n' + m).replace(/<li\b[^>]*>/gi, m => m + '- ')).body;
    e.querySelectorAll('script,style').forEach(x => x.remove()); return e.textContent.replace(/[ \t ]+/g, ' ').replace(/ ?\n ?/g, '\n').replace(/\n{2,}/g, '\n').replace(/\n- \n/g, '\n- ').trim(); };
  window.readProduct = async (d, html, it) => {
    const src = [...d.querySelectorAll('script')].map(s => s.textContent).find(t => t.startsWith(PREFIX));
    if (!src) throw new Error((/just a moment/i.test(d.title) ? 'BLOCKED: ' : '') + 'no product data in the page (' + d.title + ')');
    const box = {}; new Function('window', src)(box); const S = Object.values(box)[0].storeData, P = S.product.product, B = S.buyBox, O = B.offer, seller = S.seller.seller || {};
    if (String(P.id) !== String(it.id)) throw new Error('asked for product ' + it.id + ', got ' + P.id);
    if (O && O.currency && O.currency !== 'EUR') throw new Error('BLOCKED: currency is ' + O.currency);
    const specs = ((P.description || {}).attributes.default || []).map(a => [a.name, a.values.map(v => text(v.text)).filter(Boolean).join('; '), a.id]), attr = id => (specs.find(a => a[2] === id) || [])[1] || '';
    const desc = text(P.description.descriptionHtml), media = (P.pictureData || {}).media || [], reviews = (P.reviewMetaData || {}).numberOfReviews || 0, others = O ? Math.max(0, O.otherOffersInfo.totalNewOffers + O.otherOffersInfo.totalUsedOffers - 1) : 0;
    const groups = (S.variants.variants || []).filter(g => g.variantItems && g.variantItems.length), ids = new Set([String(P.id), ...groups.flatMap(g => g.variantItems.filter(v => !v.isSelected).map(v => String(v.idItem)))]);
    const rich = ((await api('seller-product-data/v1/pdp/items/' + P.id + '/attributes/rich_content?storefront=de')).valueList || []).filter(Boolean).join('\n'), richDoc = ECX.doc(rich);
    const summary = reviews ? (((await api('product-reviews-frontend/v1/summary/product/' + P.id)).data || {}).summary || '') : '';
    const stars = reviews ? (await api('product-reviews-frontend/v1/reviews/product/' + P.id + '?sortingType=bestFirst&page=1&pageSize=1&rating=0&withMedia=false')).ratingCounts : null;
    return {
      product_id: String(P.id), detail: 'Yes', read_at: new Date().toISOString(), price_now: O ? O.price : '', seller_now: seller.name || '', out_of_stock: !!B.isOutOfStock || !O,
      category_path: (P.breadcrumb || []).map(b => b.title).filter(t => t !== 'Startseite').join(' > '), net_content: attr('content_volume') || attr('content_weight') || attr('quantitative_ingredient_declaration'), weight: attr('weight'),
      stock: O ? O.amountLeft : 0, delivery_time: O ? O.delivery.deliveryTime || '' : '', ships_country: O ? O.delivery.country || O.delivery.countryName || '' : '', fulfilment_type: O ? O.delivery.fulfillmentType || '' : '',
      return_days: seller.returnPeriod ? +(seller.returnPeriod.match(/\d+/) || [0])[0] : '', other_offers: others, other_lowest: others && O.otherOffersInfo.lowestPrice ? O.otherOffersInfo.lowestPrice : '',
      variants: ids.size, variant_list: groups.map(g => g.title + ': ' + g.variantItems.map(v => v.title === 'undefiniert' ? v.name : v.title).join(' / ')).join(' | '),
      images: media.filter(m => m.mediaType === 'image').length, videos: media.filter(m => m.mediaType !== 'image').length, rich_content: rich ? 'Yes' : 'No', rich_chars: ECX.txt(richDoc.body).length, rich_images: richDoc.querySelectorAll('img').length,
      desc_len: desc.length, bullets: ECX.doc(P.description.descriptionHtml || '').querySelectorAll('li').length, attributes: specs.length,
      star_counts: stars ? [5, 4, 3, 2, 1].map(n => n + ' stars: ' + (stars[n] || 0)).join(' | ') : '', ai_summary: summary, bestseller: P.isBestseller ? 'Yes' : 'No',
      ingredients: attr('ingredients'), nutrition: attr('nutrition_facts'), allergens: attr('allergen'), food_name: attr('food_name'), food_company: attr('food_company'), storage: attr('instructions'), mpn_code: attr('mpn'),
      description_text: desc, specs: specs.map(a => [a[0], a[1]])
    }; };
  return 'kaufland product reader loaded'; })()
