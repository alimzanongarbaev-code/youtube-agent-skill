const { chromium } = require('playwright');
const html = `<style>body{margin:0;width:1280px;height:720px;overflow:hidden;font-family:Inter,sans-serif;color:#fff;
background:radial-gradient(circle at 75% 30%,#1d3b6e,#0b1020 70%);position:relative}
div{position:absolute;white-space:nowrap;font-weight:900}
.b{border-radius:34px;padding:26px 40px;font-size:46px}</style>
<div style="left:64px;top:52px;font-size:176px;line-height:1">ДҰРЫС</div>
<div style="left:64px;top:232px;font-size:220px;line-height:1;color:#ffd54a">СҰРА</div>
<div class="b" style="left:64px;top:520px;background:#39425c;color:#c9d0e0">«Жоспар жаса» <span style="color:#ff5d5d;margin-left:16px">✕</span></div>
<div class="b" style="left:610px;top:520px;background:#22d3b6;color:#0b1020">Кім + не + шектеу <span style="margin-left:16px">✓</span></div>
<svg style="position:absolute;left:920px;top:110px" width="300" height="300" viewBox="0 0 100 100">
<path d="M14 18h72a10 10 0 0 1 10 10v40a10 10 0 0 1-10 10H44L22 94l4-16H14A10 10 0 0 1 4 68V28a10 10 0 0 1 10-10z" fill="#22d3b6"/>
<circle cx="33" cy="42" r="6.5" fill="#0b1020"/><circle cx="67" cy="42" r="6.5" fill="#0b1020"/>
<path d="M33 57q17 14 34 0" fill="none" stroke="#0b1020" stroke-width="6" stroke-linecap="round"/></svg>`;
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1280, height: 720 } });
  await p.setContent(html); await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: 'thumbnail-01.png' }); await b.close();
})();
