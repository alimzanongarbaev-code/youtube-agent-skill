// node render3d.js <plan.json> <bg.jpg> <three dir> <out dir> [workers] [every|frame,frame]
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
(async () => {
  const [plan, bg, three, out, wk = '4', sel] = process.argv.slice(2), P = JSON.parse(fs.readFileSync(plan)), es = require(path.resolve(three, 'node_modules/esbuild'));
  const js = es.buildSync({ entryPoints: [path.join(__dirname, 'scene3d.js')], bundle: true, write: false, minify: true, nodePaths: [path.resolve(three, 'node_modules')] }).outputFiles[0].text;
  const font = fs.readFileSync('/usr/share/fonts/opentype/inter/Inter-Black.otf').toString('base64'), bgu = 'data:image/jpeg;base64,' + fs.readFileSync(bg).toString('base64');
  let q = P.map((s, i) => [s, i]).filter(([s]) => s); if (sel) { const k = new Set(sel.split(',').map(Number)); q = q.filter(([, i]) => k.has(i)); } fs.mkdirSync(out, { recursive: true });
  const t0 = Date.now(), total = q.length; await Promise.all(Array.from({ length: Math.min(+wk, total) }, async () => {
    const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage(); p.on('pageerror', e => { console.error(e.message); process.exit(1); });
    await p.setContent(`<style>@font-face{font-family:Inter;src:url(data:font/otf;base64,${font});font-weight:100 900}</style><body>`); await p.evaluate(() => Promise.all([document.fonts.load('900 50px Inter', 'Әқ1')])); await p.addScriptTag({ content: js }); await p.evaluate(u => window.init(u), bgu);
    for (let j; (j = q.shift());) { const u = await p.evaluate(s => window.draw(s), j[0]); fs.writeFileSync(`${out}/${String(j[1]).padStart(4, '0')}.${u.startsWith('data:image/png') ? 'png' : 'jpg'}`, Buffer.from(u.split(',')[1], 'base64')); } await b.close();
  })); console.log(total, 'frames', ((Date.now() - t0) / 1000).toFixed(1), 's');
})();
