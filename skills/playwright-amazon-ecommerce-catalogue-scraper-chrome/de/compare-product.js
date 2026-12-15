// Smoke test for a product page: compares the record of a fetched copy with the live page. diffs must be empty.
(async () => { const id = (location.pathname.match(/\/dp\/([A-Z0-9]{10})/) || [])[1], url = 'https://www.amazon.de/dp/' + id, html = await ECX.get(url), r = await readDetail(ECX.doc(html), html, { id, url });
  const T = s => ECX.txt(document.querySelector(s)), has = (s, v) => T(s).includes(v), eur = v => v.toLocaleString('de-DE', { minimumFractionDigits: 2 }), diffs = [], say = (k, ok, live) => { if (!ok) diffs.push([k, r[k], live.slice(0, 160)]); };
  say('name', T('#productTitle') === r.name, T('#productTitle'));
  say('price', r.price === '' ? !T('#corePriceDisplay_desktop_feature_div') : has('#corePriceDisplay_desktop_feature_div', eur(r.price)) || has('#corePrice_feature_div', eur(r.price)), T('#corePriceDisplay_desktop_feature_div'));
  say('seller', !r.seller || has('#buybox', r.seller) || has('#sellerProfileTriggerId', r.seller), T('#buybox')); say('seller', !!r.seller || r.price === '', T('#buybox'));
  say('review_count', r.review_count ? has('#acrCustomerReviewText', r.review_count.toLocaleString('de-DE')) : !T('#acrCustomerReviewText'), T('#acrCustomerReviewText'));
  say('availability', !r.availability || document.body.textContent.replace(/\s+/g, ' ').includes(r.availability.slice(0, 20)) || /Kaufoptionen/.test(r.availability), T('#availability'));
  say('review_summary', T('[data-testid="overall-summary"]') === r.review_summary, T('[data-testid="overall-summary"]')); say('ingredients', T('#nic-ingredients-content').slice(0, 2500) === r.ingredients, T('#nic-ingredients-content'));
  say('enhanced', r.enhanced === !!(T('#aplus') || T('#aplusBrandStory_feature_div')), T('#aplus')); say('asin_shown', r.asin_shown === id, r.asin_shown);
  const { attrs, bullets, description, nutrition, buybox, ...short } = r; return JSON.stringify({ diffs, record: short }); })()
