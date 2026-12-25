const { chromium } = require('playwright');
const base = `<style>body{margin:0;font-family:Inter,sans-serif;color:#fff;overflow:hidden;
background:radial-gradient(circle at 75% 20%,#1d3b6e,#0b1020 65%)}</style>`;
// chat bubble with a smile and an AI spark
const mark = s => `<svg width="${s}" height="${s}" viewBox="0 0 100 100">
<path d="M14 18h72a10 10 0 0 1 10 10v40a10 10 0 0 1-10 10H44L22 94l4-16H14A10 10 0 0 1 4 68V28a10 10 0 0 1 10-10z" fill="#22d3b6"/>
<circle cx="33" cy="42" r="6.5" fill="#0b1020"/><circle cx="67" cy="42" r="6.5" fill="#0b1020"/>
<path d="M33 57q17 14 34 0" fill="none" stroke="#0b1020" stroke-width="6" stroke-linecap="round"/>
<path d="M86 0l3.5 9.500 9.500 3.500-9.500 3.500-3.500 9.500-3.500-9.500-9.500-3.500 9.500-3.500z" fill="#ffd54a"/></svg>`;
const logo = `${base}<div style="width:800px;height:800px;display:flex;align-items:center;justify-content:center">${mark(500)}</div>`;
const banner = `${base}<div style="width:2560px;height:1440px;display:flex;align-items:center;justify-content:center;gap:64px">
${mark(300)}<div><div style="font-size:136px;font-weight:900;line-height:1.1;white-space:nowrap">Цифрлық <span style="color:#22d3b6">Дос</span></div>
<div style="font-size:50px;margin-top:20px;color:#c9d4ea;white-space:nowrap">AI құралдары қарапайым тілмен</div></div></div>`;
(async () => {
  const b = await chromium.launch();
  for (const [name, html, w, h] of [['logo', logo, 800, 800], ['banner', banner, 2560, 1440]]) {
    const p = await b.newPage({ viewport: { width: w, height: h } });
    await p.setContent(html); await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: name + '.png' });
    if (name === 'banner') console.log(await p.evaluate(() => {
      const r = [...document.querySelectorAll('body>div>*')].map(e => e.getBoundingClientRect());
      return [Math.min(...r.map(x=>x.left)), Math.max(...r.map(x=>x.right)), Math.min(...r.map(x=>x.top)), Math.max(...r.map(x=>x.bottom))];
    }), 'safe: x 507-2053, y 508-931');
  }
  await b.close();
})();
