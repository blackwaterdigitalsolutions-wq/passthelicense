// Print each rendered guide HTML to a Letter PDF, plus a PNG of every page for review.
const {chromium} = require('playwright');
const path = require('path'), fs = require('fs');
const dir = __dirname;
const idx = JSON.parse(fs.readFileSync(path.join(dir, 'out', 'index.json'), 'utf8'));
(async () => {
  const b = await chromium.launch({executablePath: '/opt/pw-browsers/chromium-1194/chrome-linux/chrome', args: ['--no-sandbox']});
  const page = await b.newPage();
  for (const [slug, short] of Object.entries(idx)) {
    await page.goto('file://' + path.join(dir, slug + '.html'));
    await page.evaluate(() => document.fonts.ready);
    const pdf = path.join(dir, 'out', slug + '.pdf');
    await page.pdf({path: pdf, format: 'Letter', printBackground: true, preferCSSPageSize: true,
      displayHeaderFooter: true, headerTemplate: '<span></span>',
      footerTemplate: `<div style="width:100%;margin:0 .6in;display:flex;justify-content:space-between;font-family:Helvetica,Arial,sans-serif;font-size:7px;color:#525b78;border-top:.5px solid #d9deea;padding-top:5px">
        <span><b style="color:#1d2b6b">Pass the License</b> &nbsp;|&nbsp; ${short}</span>
        <span>passthelicense.com &nbsp;|&nbsp; Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>`});
    console.log('pdf', slug);
  }
  await b.close();
})();
