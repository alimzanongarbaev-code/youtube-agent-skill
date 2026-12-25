const fs = require('fs'), { chromium } = require('playwright'), dir = process.argv[2];
const D = JSON.parse(fs.readFileSync(`${dir}/timing.json`));
(async () => {
  const b = await chromium.launch(), p = await b.newPage();
  await p.setContent('<canvas id=c></canvas><div style="font-family:Inter;font-weight:900">ҚӘ</div>'); await p.evaluate(() => document.fonts.ready);
  await p.addScriptTag({ content: `const D = ${JSON.stringify(D)};\n` + fs.readFileSync('draw.js', 'utf8') });
  const l = D.lines.find(l => l.ch.startsWith('ӨТІРІК') && l.who === 'C');
  const url = await p.evaluate(t => {
    draw(t, true);
    const c = document.getElementById('c').getContext('2d');
    c.textAlign = 'center'; c.textBaseline = 'middle';
    c.fillStyle = '#0b1020'; c.fillRect(0, 0, 1920, 200); c.fillRect(0, 735, 1920, 345);
    c.font = '900 120px Inter'; c.fillStyle = '#fff'; c.fillText('AI-ДАН СҰРАДЫМ', 960, 108);
    c.font = '900 190px Inter'; c.fillStyle = '#ffd54a'; c.fillText('ӨТІРІК АЙТАСЫҢ БА?', 960, 905, 1820);
    const o = document.createElement('canvas'); o.width = 1280; o.height = 720; o.getContext('2d').drawImage(document.getElementById('c'), 0, 0, 1280, 720);
    return o.toDataURL('image/jpeg', .92).split(',')[1];
  }, l.start + 1);
  fs.writeFileSync('../brand/thumbnail-02.jpg', Buffer.from(url, 'base64')); await b.close();
})();
