// Compares the live product page in the tab with the record of readProduct. Run it on a product page after ecx.js, kaufland-reader.js and
// kaufland-product.js. Good result: diffs []. It scrolls to the reviews, because the page loads the stars only there.
(async () => { const wait = ms => new Promise(r => setTimeout(r, ms)), id = location.pathname.match(/product\/(\d+)/)[1], url = 'https://www.kaufland.de/product/' + id + '/';
  for (let y = 0; y < document.body.scrollHeight; y += 700) { scrollTo(0, y); await wait(250); } await wait(2500);
  const T = document.body.innerText.replace(/[\s ]+/g, ' '), html = await ECX.get(url), r = await readProduct(ECX.doc(html), html, { id, url }), diffs = [], no = (k, ok) => { if (!ok) diffs.push([k, r[k]]); };
  no('price_now', T.includes(kfEur(r.price_now))); no('seller_now', T.includes(r.seller_now)); no('other_lowest', !r.other_lowest || T.includes('ab ' + kfEur(r.other_lowest))); no('other_offers', !!r.other_lowest === /Angebote von anderen Verkäufern/.test(T));
  const total = (r.star_counts.match(/: (\d+)/g) || []).map(x => +x.slice(2)), n = total.reduce((a, b) => a + b, 0), shown = [...T.matchAll(/(\d+)% der Bewertungen haben (\d) Sterne/g)].map(m => +m[1]);
  no('star_counts', n ? total.every((c, i) => Math.round(c / n * 100) === shown[i]) : !shown.some(Boolean)); no('ai_summary', !r.ai_summary || T.includes(r.ai_summary.replace(/\s+/g, ' ').slice(0, 60)));
  for (const [k, v] of r.specs) if (!v.split('; ').every(x => T.includes(x.replace(/\s+/g, ' ').trim().slice(0, 60)))) diffs.push(['spec ' + k, v.slice(0, 80)]);
  const first = r.description_text.split('\n').find(l => l.length > 25); no('description_text', !first || T.includes(first.replace(/^- /, '').replace(/\s+/g, ' ').slice(0, 60)));
  return JSON.stringify({ id, diffs, record: { ...r, description_text: r.description_text.slice(0, 160), specs: r.specs.length } }); })()
