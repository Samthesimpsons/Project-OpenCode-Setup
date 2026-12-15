(function () {
  if (window.ECX && ECX.v === '2.3') return 'ECX ready, state kept: ' + JSON.stringify(ECX.status());
  const X = window.ECX = { v: '2.3', job: null, strikes: 0, state: { meta: {}, queries: [], hits: [], products: {}, failures: [] } };
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const WALL = /captcha|robot check|are you a (human|robot)|verify (that )?you are (a )?human|unusual traffic|access denied|px-captcha|challenge-platform/i;
  // Same-origin GET with the shopper's own cookies. Retries soft errors, stops on bot walls.
  // Send the Accept header of a page load: with fetch's default */*, Amazon search pages leave out every sponsored tile.
  const ACCEPT = 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8';
  X.get = async url => {
    for (let i = 0; ; i++) {
      let r, t;
      try { r = await fetch(url, { credentials: 'include', headers: { Accept: ACCEPT } }); t = await r.text(); }
      catch (e) { if (i >= 2) throw e; await sleep(1500 * (i + 1)); continue; }
      if ([403, 429, 503].includes(r.status) || (t.length < 30000 && WALL.test(t))) {
        if (++X.strikes >= 3) throw new Error('BLOCKED: HTTP ' + r.status + ' ' + url);
        await sleep(5000 * X.strikes); continue;
      }
      X.strikes = 0;
      if (!r.ok) { if (i >= 2 || r.status === 404) throw new Error('HTTP ' + r.status); await sleep(1500 * (i + 1)); continue; }
      return t;
    }
  };
  X.doc = html => new DOMParser().parseFromString(html, 'text/html');
  // Visible text of an element, without scripts or styles (rich content blocks carry kilobytes of CSS).
  X.txt = el => { if (!el) return ''; const c = el.cloneNode(true); if (c.querySelectorAll) c.querySelectorAll('script,style,noscript').forEach(x => x.remove()); return (c.textContent || '').split(String.fromCharCode(8206)).join('').split(String.fromCharCode(8207)).join('').replace(/\s+/g, ' ').trim(); };
  // JSON array or object that follows a marker in page source: ECX.json(html, '"videos":') -> parsed value or null.
  X.json = (html, marker) => { const i = html.indexOf(marker); if (i < 0) return null; const s = html.slice(i + marker.length).search(/[\[{]/); if (s < 0) return null; const a = i + marker.length + s; let d = 0, q = false, e = false;
    for (let j = a; j < html.length && j < a + 2e6; j++) { const ch = html[j]; if (q) { if (e) e = false; else if (ch === '\\') e = true; else if (ch === '"') q = false; continue; }
      if (ch === '"') q = true; else if (ch === '[' || ch === '{') d++; else if (ch === ']' || ch === '}') { if (--d === 0) { try { return JSON.parse(html.slice(a, j + 1)); } catch (x) { return null; } } } } return null; };
  X.num = s => { const m = String(s == null ? '' : s).replace(/\s/g, '').match(/-?[\d.,]+/); if (!m) return null; let v = m[0];
    const c = v.lastIndexOf(','), d = v.lastIndexOf('.');
    if (c > -1 && d > -1) v = c > d ? v.replace(/\./g, '').replace(',', '.') : v.replace(/,/g, '');
    else if (c > -1) v = /,\d{3}$/.test(v) ? v.replace(/,/g, '') : v.replace(',', '.');
    else if (/^\d{1,3}(\.\d{3})+$/.test(v)) v = v.replace(/\./g, '');
    return isNaN(+v) ? null : +v; };
  // Background job: X.run('pdp', items, async item => {...}, {concurrency: 3, delayMs: 400}); poll X.status().
  X.run = (name, items, worker, o = {}) => {
    if (X.job && X.job.running) return 'busy: ' + X.job.name;
    const job = X.job = { name, total: items.length, done: 0, failed: [], running: true, stopped: null, t0: Date.now() };
    let next = 0;
    const lane = async () => {
      while (job.running && next < items.length) {
        const item = items[next++];
        try { await worker(item); }
        catch (e) { const f = [item && (item.url || item.keyword) || String(item), e.message]; job.failed.push(f); if (name === 'products') X.state.failures.push(f);
          if (/^BLOCKED/.test(e.message)) { job.stopped = e.message; job.running = false; break; } }
        job.done++;
        await sleep((o.delayMs == null ? 400 : o.delayMs) * (0.7 + 0.6 * Math.random()));
      }
    };
    Promise.all(Array.from({ length: Math.min(o.concurrency || 3, 5) }, lane)).then(() => { job.running = false; job.ms = Date.now() - job.t0; });
    return 'started ' + name + ': ' + items.length + ' items';
  };
  // Listing driver. listPage(query, pageNo) -> { total, tiles: [{product_id, url, name, brand, price, placement, ...}], hasMore }
  // Positions count every tile in the order a shopper sees it, including products the site shows again. limit = tiles per keyword (omit for everything).
  X.collect = (queries, listPage, o = {}) => X.run('listing', queries, async q => {
    const kw = q.keyword, seen = new Set(), limit = o.limit || Infinity; let pos = 0, total = null, repeats = 0;
    if (X.state.queries.some(x => x.keyword === kw)) return;   // already collected: a second call does nothing
    X.state.hits = X.state.hits.filter(h => h.keyword !== kw);
    for (let page = 1; pos < limit && page <= 300; page++) {
      const r = await listPage(q, page), start = X.state.hits.length; let fresh = 0;
      if (total == null && r.total != null) total = r.total;
      for (const t of r.tiles || []) {
        if (pos >= limit) break;
        t.placement = /^s/i.test(t.placement || '') ? 'Sponsored' : 'Organic';
        const key = t.placement[0] + (t.product_id || t.url);
        if (seen.has(key)) repeats++; else { seen.add(key); fresh++; }
        X.state.hits.push({ keyword: kw, position: ++pos, page, ...t });   // every tile keeps its true position, repeats included
      }
      if (!fresh) { const n = X.state.hits.length - start; pos -= n; repeats -= n; X.state.hits.length = start; break; }   // a page of nothing new: the site is looping
      if (r.hasMore === false) break;
      await sleep((o.delayMs || 600) * (0.7 + 0.6 * Math.random()));
    }
    X.state.queries = X.state.queries.filter(x => x.keyword !== kw).concat({ keyword: kw, url: q.url, site_total: total, collected: pos, repeats });
  }, { concurrency: 1, delayMs: o.delayMs || 600 });
  // Product-page driver. readProduct(doc, html, {id, url}) -> record. Skips products already read, so calling it again retries failures.
  // o.filter(hit) -> true limits which products are read (a product is read when any of its tiles passes).
  X.products = (readProduct, o = {}) => {
    const seen = new Set(), todo = []; X.state.failures = [];
    for (const h of X.state.hits) { const id = String(h.product_id || h.url); if (seen.has(id) || X.state.products[id] || (o.filter && !o.filter(h))) continue; seen.add(id); todo.push({ id, url: h.url }); }
    return X.run('products', todo, async it => {
      const html = await X.get(it.url), rec = await readProduct(X.doc(html), html, it);
      if (rec) X.state.products[it.id] = rec;
    }, o);
  };
  // Focus brands (focus.json): ECX.focusGroup(hit, focus) -> group name or null. Each list entry is "Name|alias|alias".
  // The brand field decides first; the product name only when the brand is missing or only a parent brand (focus_parents).
  // An alias that starts with "=" matches only a whole brand field, never a product name ("=Extra": the gum brand, not "Extra Dark").
  X.fold = s => String(s == null ? '' : s).replace(/['‘’`´]/g, '').normalize('NFKD').replace(/[^\x00-\x7f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  X.focusGroup = (h, f) => { const G = Object.entries(f.focus_brands || {}), b = X.fold(h.brand),
      has = (hay, e, isBrand) => e.split('|').some(a => a[0] === '=' ? isBrand && X.fold(a.slice(1)) === hay : (' ' + hay + ' ').includes(' ' + X.fold(a) + ' '));
    for (const [g, es] of G) if (b && es.some(e => has(b, e, true))) return g;
    if (!b || (f.focus_parents || []).some(p => X.fold(p) === b)) { const n = X.fold(h.name); for (const [g, es] of G) if (es.some(e => has(n, e))) return g; }
    return null; };
  X.status = () => { const j = X.job, s = X.state, el = j ? (j.ms || Date.now() - j.t0) / 1000 : 0;
    return { job: j && j.name, running: !!(j && j.running), done: j && j.done, total: j && j.total, failed: j ? j.failed.length : 0, stopped: j && j.stopped,
      seconds: Math.round(el), etaSeconds: j && j.running && j.done ? Math.round(el / j.done * (j.total - j.done)) : 0,
      queries: s.queries.length, hits: s.hits.length, products: Object.keys(s.products).length }; };
  // Hand the data to the chat: gzip + base64url, in marked slices the workspace reassembles and hash-checks.
  // Slices are padded past the tool host's display limit so each one is saved to a file instead of printed.
  X.pack = async (size = 200000) => {
    const gz = await new Response(new Blob([JSON.stringify(X.state)]).stream().pipeThrough(new CompressionStream('gzip'))).arrayBuffer();
    const u8 = new Uint8Array(gz); let s = '';
    for (let i = 0; i < u8.length; i += 32768) s += String.fromCharCode.apply(null, u8.subarray(i, i + 32768));
    X._b = btoa(s).replace(/\+/g, '-').replace(/\//g, '_'); const n = Math.max(1, Math.ceil(X._b.length / size)); X._n = Math.ceil(X._b.length / n); X._pad = size;
    const h = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(X._b));
    return { chars: X._b.length, slices: n, sha256: [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, '0')).join('') };
  };
  X.slice = i => { const s = 'ECX1:' + i + ':' + X._b.slice(i * X._n, (i + 1) * X._n) + ':END'; return s + '.'.repeat(Math.max(0, X._pad - s.length)); };
  return 'ECX 2.3 loaded';
})()
