// Knuspr.de product reader: readProduct(id, url) gives one detail record. Load it after knuspr-reader.js.
// One request gives the product page HTML. Its script __NEXT_DATA__ holds everything that the page shows about the product.
// "", [] or 0 = the page shows nothing. null = the page has no such field.
(() => {
  const clean = s => String(s == null ? '' : s).replace(/[‎‏]/g, '').replace(/[ \t ]+/g, ' ').trim();
  const text = html => { const e = new DOMParser().parseFromString((html || '').replace(/<(br|\/p|\/div|\/h\d|\/li|\/ul|\/tr)\b[^>]*>/gi, m => '\n' + m).replace(/<li\b[^>]*>/gi, m => m + '- '), 'text/html').body;
    e.querySelectorAll('script,style').forEach(x => x.remove()); return e.textContent.replace(/[ \t ]+/g, ' ').replace(/ ?\n ?/g, '\n').replace(/\n{2,}/g, '\n').replace(/\n- \n/g, '\n- ').trim(); };
  const NUTRIENTS = [['energyKJ', 'Energie'], ['energyKCal', 'Energie'], ['fats', 'Fett'], ['saturatedFats', 'davon gesättigte Fettsäuren'], ['carbohydrates', 'Kohlenhydrate'], ['sugars', 'davon Zucker'], ['protein', 'Eiweiß'], ['salt', 'Salz'], ['fiber', 'Ballaststoffe']];
  const part = i => clean(i.title) + (i.ingredients && i.ingredients.length ? ' (' + i.ingredients.map(part).join(', ') + ')' : '');
  let place = '';
  window.readProduct = async (id, url) => {
    place = place || await knPlace(); if (place !== 'Berlin') throw new Error('BLOCKED: delivery place is "' + place + '", not Berlin (10115)');
    const r = await fetch(url, { credentials: 'include', headers: { Accept: 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8' } });
    if (r.status === 404 || r.status === 410) return { product_id: String(id), gone: r.status };
    if (!r.ok) throw new Error((r.status === 403 || r.status === 429 ? 'BLOCKED: ' : '') + 'HTTP ' + r.status + ' ' + url);
    const html = await r.text(), s = new DOMParser().parseFromString(html, 'text/html').getElementById('__NEXT_DATA__'); if (!s) throw new Error('no product data in ' + url);
    const P = JSON.parse(s.textContent).props.pageProps, Q = P.dehydratedState.queries;
    if (String(P.productId) !== String(id)) throw new Error('asked for product ' + id + ', got ' + P.productId);
    const get = (...key) => { const q = Q.find(q => key.every((k, i) => q.queryKey[i] === k) && (JSON.stringify(q.queryKey[key.length]) || '').includes(String(id))); return q ? q.state.data : undefined; };
    const c = get('productCardInfo'), e = get('product', 'detail-enrichment'), d = get('product', 'detail-content'), sum = get('productSummary') || {}, rec = get('product-recipes') || [], ftu = get('ftuProperties') || {};
    if (!c || !e || !d) throw new Error('product data is not complete for ' + id);
    const pr = c.prices, sale = pr.salePrice != null && pr.salePrice < pr.originalPrice, comp = d.composition || {}, nut = (comp.nutritionalValues || [])[0], v = nut ? nut.values : {}, al = comp.allergens || {}, social = (e.socialProof || []).map(x => clean(x.text));
    const amount = k => v[k] && v[k].amount != null ? v[k].amount : '', has = k => v[k] && v[k].amount != null, num = re => { const m = social.map(t => t.match(re)).find(Boolean); return m ? +m[1].replace(/\./g, '') : ''; };
    const desc = text(d.description), ingredients = (comp.ingredients || []).map(part).join(', ') || text(comp.plainIngredients), countries = (e.header.countries || []).map(clean);
    const nutrition = NUTRIENTS.filter(([k]) => has(k)).map(([k, n]) => [n + (k === 'energyKJ' ? ' (kJ)' : k === 'energyKCal' ? ' (kcal)' : ''), v[k].amount + ' ' + v[k].unit]);
    return {
      product_id: String(id), detail: 'Yes', read_at: new Date().toISOString(), price_now: sale ? pr.salePrice : pr.originalPrice == null ? '' : pr.originalPrice, stock_now: c.stock.maxAvailableAmount,
      availability_now: c.stock.availabilityStatus === 'AVAILABLE' ? 'Available' : clean(c.stock.availabilityReason) || 'Not available', badges_now: [...new Set([...c.badges, ...(e.badges || []), ...(e.pdBadges || [])].filter(b => b.position !== 'CTA_BUTTON').map(b => clean(b.text || b.label || b.slug)).filter(Boolean))],
      category_path: (e.breadcrumbs || []).map(b => clean(b.name)).join(' > '), origin: countries.join(', '),
      images: (e.gallery.images || []).length, videos: Object.entries(e.gallery).filter(([k, x]) => /video/i.test(k) && x).flatMap(([, x]) => [].concat(x)).length, gallery_keys: Object.keys(e.gallery).join(','),
      desc_len: desc.length, bullets: (d.description || '').match(/<li\b/gi) ? (d.description.match(/<li\b/gi) || []).length : 0, description_text: desc, summary: clean(sum.content),
      ingredients, allergens: (al.contained || []).map(clean).join(', '), traces: (al.possiblyContained || []).map(clean).join(', '),
      nutrition: nut && nutrition.length ? 'per ' + clean(nut.portion) + ': ' + nutrition.map(n => n[0] + ' ' + n[1]).join(', ') : '', portion: nut ? clean(nut.portion) : '', kcal: amount('energyKCal'), sugar: amount('sugars'), salt: amount('salt'),
      favourites: num(/^([\d.]+) Kunden haben das Produkt als Favorit/), repeat_share: num(/^(\d+) % der Kunden kaufen regelmäßig/), social, orders: ftu.frequentPurchases && ftu.frequentPurchases.count || '',
      recipes: rec.length, shelf_life: e.shelfLife ? clean(typeof e.shelfLife === 'object' ? e.shelfLife.text || JSON.stringify(e.shelfLife) : e.shelfLife) : '', safety: text(d.adviceForSafeUse), attachments: (d.attachments || []).length,
      promo_sections: (e.promoSections || []).map(x => clean(x.title || x.text || JSON.stringify(x))), multipack: e.prices.multipack ? JSON.stringify(e.prices.multipack) : '', ratings: c.ratings,
      specs: [['Herkunftsland', countries.join(', ')], ...nutrition.map(n => [n[0] + ' pro ' + clean(nut.portion), n[1]]), ['Zutaten', ingredients], ['Allergene', (al.contained || []).map(clean).join(', ')], ['Kann enthalten', (al.possiblyContained || []).map(clean).join(', ')], ['Hinweise zur sicheren Verwendung', text(d.adviceForSafeUse)]].filter(x => x[1])
    }; };
  return 'knuspr product reader loaded'; })()
