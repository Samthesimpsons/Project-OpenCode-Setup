// clear-amazon-cookies.js — delete the amazon.com cookies that page JavaScript can reach.
// Run it on https://www.amazon.com/robots.txt with <base>/scripts/pw-run.sh. That page runs no Amazon scripts.
// The Playwright extension blocks the browser cookie commands (Storage.clearCookies, Storage.setCookies),
// so the delete must run in the page. HttpOnly cookies (sp-cdn) are out of reach of page JavaScript and stay.
(async () => {
  if (location.href !== 'https://www.amazon.com/robots.txt') throw new Error('Open https://www.amazon.com/robots.txt first. Current page: ' + location.href);
  // Amazon pages send beacons (/rd/uedata) when the tab leaves them. A late reply sets a new session-id,
  // so wait for these replies before the delete, and look again after it.
  const wait = ms => new Promise(r => setTimeout(r, ms));
  await wait(5000);
  const before = await cookieStore.getAll();
  for (const c of before) await cookieStore.delete({ name: c.name, domain: c.domain ?? undefined, path: c.path });
  await wait(3000);
  const left = (await cookieStore.getAll()).map(c => c.name);
  if (left.length) throw new Error('Cookies not deleted: ' + left.join(', '));
  return 'deleted ' + before.length + ': ' + before.map(c => c.name).join(', ');
})()
