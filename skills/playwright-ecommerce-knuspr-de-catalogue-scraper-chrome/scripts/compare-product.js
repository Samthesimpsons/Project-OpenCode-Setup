// Compares the live product page in the tab with the record of readProduct. Run it on a product page, after knuspr-reader.js and knuspr-product.js.
// Good result: diffs []. "headings" lists the section titles of the live page: a title that the reader does not know can be new data.
(async () => {
  const norm = s => (s || '').replace(/[‎‏]/g, '').replace(/\s+/g, ' ').trim(), sleep = ms => new Promise(r => setTimeout(r, ms));
  for (let i = 0; i < 14; i++) { window.scrollBy(0, 600); await sleep(250); } window.scrollTo(0, 0); await sleep(400);
  const id = location.pathname.match(/^\/(\d+)-/)[1], r = await readProduct(id, location.origin + location.pathname), t = norm((document.querySelector('main') || document.body).innerText), low = t.toLowerCase(), diffs = [];
  const no = (k, ok) => { if (!ok) diffs.push([k, typeof r[k] === 'string' ? r[k].slice(0, 160) : r[k]]); }, eur = n => n.toFixed(2).replace('.', ''), inText = s => low.includes(norm(s).toLowerCase());
  no('price_now', r.price_now === '' || t.replace(/[^\d€ ]/g, '').split(/[ €]+/).some(x => +x === +eur(r.price_now)));
  no('origin', r.origin ? r.origin.split(', ').every(inText) : !inText('Herkunftsland')); no('ingredients', r.ingredients ? r.ingredients.split(/, | \(|\)/).filter(x => x.length > 2).every(inText) : !inText('Zusammensetzung & Allergene') || !!r.allergens);
  no('allergens', r.allergens.split(', ').filter(Boolean).every(inText)); no('traces', r.traces.split(', ').filter(Boolean).every(inText));
  no('nutrition', r.nutrition ? r.specs.filter(s => / pro /.test(s[0])).every(s => inText(s[1])) : !inText('Nährwerte pro')); no('description_text', !r.description_text || r.description_text.split('\n').slice(0, 2).every(l => inText(l.replace(/^- /, '').slice(0, 60))));
  no('summary', r.summary ? inText(r.summary.slice(0, 50)) : !inText('Produktzusammenfassung')); no('social', r.social.every(inText)); no('badges_now', r.badges_now.every(inText)); no('safety', !r.safety || inText(r.safety.slice(0, 50)));
  return JSON.stringify({ id, name: norm((document.querySelector('h1') || {}).innerText), diffs, headings: [...new Set([...document.querySelectorAll('main h2, main h3, main h4, h2, h3')].map(h => norm(h.innerText)).filter(x => x && x.length < 60))].slice(0, 40), record: r }); })()
