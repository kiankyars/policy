// Pages through OSBA's public "Bond and local option election results" grid and saves the JSON each page loads.
// usage: NODE_PATH=$(npm root -g) node or_osba_export.js <folder>
const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const out = process.argv[2]; fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(); const p = await b.newPage(); let n = 1;
  const wait = () => p.waitForResponse(r => r.url().includes('/Data/Grid/') && r.status() == 200, { timeout: 30000 });
  let w = wait(); await p.goto('https://osba.enviseams.com/MyResources/links/bond-elections', { waitUntil: 'domcontentloaded', timeout: 45000 });
  let r = await w; fs.writeFileSync(`${out}/page_${n}.json`, await r.text()); await p.waitForTimeout(3000);
  while (n < 30) {
    const nx = p.locator('.k-pager-wrap a[aria-label*="next page" i], .k-pager-wrap a[title*="next page" i], .k-pager a[title*="next page" i]').first();
    const cls = await nx.getAttribute('class').catch(() => null);
    if (!cls || cls.includes('k-state-disabled') || cls.includes('k-disabled')) break;
    w = wait(); await nx.click(); r = await w; n++; fs.writeFileSync(`${out}/page_${n}.json`, await r.text()); await p.waitForTimeout(1500);
  }
  console.log('pages', n); await b.close();
})().catch(e => { console.error(e); process.exit(1); });
