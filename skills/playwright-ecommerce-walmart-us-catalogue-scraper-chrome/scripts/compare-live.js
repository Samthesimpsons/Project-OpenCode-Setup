// compare-live.js — pre-scan check: does ECX.get serve the same results page as a page load?
// Open the keyword URL in the tab first (playwright-cli goto), load ecx.js, then run this file with pw-run.sh.
// It compares the live page's own data with a fetched copy of the same URL: ad slots and organic order.
(async () => {
  const seq = nd => nd.props.pageProps.initialData.searchResult.itemStacks
    .filter(s => s.layoutEnum === 'GRID' && !(s.meta && s.meta.subType === 'SECONDARY_STACK'))
    .flatMap(s => s.items || []).filter(i => i.__typename === 'Product').map(i => (i.isSponsoredFlag ? 'S' : 'o') + i.usItemId);
  const live = seq(JSON.parse(document.getElementById('__NEXT_DATA__').textContent));
  await new Promise(r => setTimeout(r, 25000));   // the results-page pace
  const got = seq(JSON.parse(ECX.doc(await ECX.get(location.pathname + location.search)).getElementById('__NEXT_DATA__').textContent));
  const slots = a => a.map(x => x[0]).join(''), org = a => a.filter(x => x[0] === 'o');
  const diff = org(live).map((x, i) => x === org(got)[i] ? null : i + 1).filter(Boolean);
  return JSON.stringify({ tiles: [live.length, got.length], sameSlots: slots(live) === slots(got), organicDiffAt: diff, slotsLive: slots(live), slotsFetch: slots(got) });
})()
