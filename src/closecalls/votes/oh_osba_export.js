// Exports the OSBA public levy-results database with the site's own guest "Export Records..." command.
// usage: NODE_PATH=$(npm root -g) node oh_osba_export.js <output.csv>
const { chromium } = require('playwright'); const fs=require('fs');
(async()=>{
  const target=process.argv[2];
  const b=await chromium.launch();
  const ctx=await b.newContext({viewport:{width:1500,height:1100},acceptDownloads:true});
  let got=null;
  const watch=pg=>{pg.on('download',async d=>{console.log('download',d.suggestedFilename()); got=d;}); pg.on('dialog',async d=>{console.log('dialog',d.type(),d.message()); await d.dismiss();});};
  ctx.on('page',pg=>{console.log('new page',pg.url()); watch(pg);});
  ctx.on('response',r=>{const h=r.headers(); if(/attachment|csv|octet/.test((h['content-disposition']||'')+(h['content-type']||''))) console.log('resp',r.status(),r.url().slice(0,200),h['content-type'],h['content-disposition']);});
  const p=await ctx.newPage();
  await p.goto('https://fms.ohioschoolboards.org/fmi/webd/LevyResults',{waitUntil:'load',timeout:45000});
  await p.waitForTimeout(8000);
  await p.mouse.click(393,37); await p.waitForTimeout(2000);
  await p.getByText('Show All Records').last().click(); await p.waitForTimeout(5000);
  await p.mouse.click(24,21); await p.waitForTimeout(1800);
  await p.getByText('File',{exact:true}).last().click(); await p.waitForTimeout(1500);
  await p.getByText('Export Records...').last().click(); await p.waitForTimeout(3000);
  const w=p.locator('.v-window').last();
  await w.locator('input[type=text]').first().fill('levyresults');
  await w.locator('select').first().selectOption({label:'Comma-Separated Text'}); await p.waitForTimeout(800);
  await w.getByText('OK',{exact:true}).click(); await p.waitForTimeout(3500);
  const w2=p.locator('.v-window').last();
  await w2.getByText('Move All',{exact:true}).click(); await p.waitForTimeout(2500);
  const btn=w2.locator('.v-button',{hasText:/^\s*Export\s*$/}).last();
  console.log('export buttons',await w2.locator('.v-button').allInnerTexts());
  await btn.click();
  // the app then shows a "Download Files" window with one button per file
  const fb=p.locator('.v-window').last().getByText('levyresults.csv').last();
  await fb.waitFor({timeout:40000}); await p.waitForTimeout(1500); await fb.click();
  for(let i=0;i<8&&!got;i++){ await p.waitForTimeout(3000); }
  await p.screenshot({path:target+'.after.png'});
  if(!got){ console.log('windows after:',await p.evaluate(()=>[...document.querySelectorAll('.v-window,.v-Notification')].map(e=>e.innerText).join('\n##\n').slice(0,1500))); console.log('links',await p.evaluate(()=>[...document.querySelectorAll('a[href]')].map(a=>a.href).join('\n').slice(0,1500))); }
  else await got.saveAs(target);
  await b.close();
  if(!got) process.exit(1);
})().catch(e=>{console.error(e);process.exit(1)});
