// Shorts over the 3D character still: node hero.js <work dir> <hero.png> <chapter> <out name> <title>
const fs = require('fs'), { spawn } = require('child_process'), { chromium } = require('playwright');
const [dir, img, chapter, name, title] = process.argv.slice(2), FPS = 24;
const D = JSON.parse(fs.readFileSync(`${dir}/timing.json`));
const i = D.chapters.findIndex(c => c[1].startsWith(chapter));
const a = D.chapters[i][0] + 1.4, z = D.chapters[i + 1]?.[0] ?? D.total;
const lines = D.lines.filter(l => l.from >= D.chapters[i][0] && l.from < z).map(l => {
  // cut each line into bubbles of up to 3 words, timed by character count
  const w = l.text.split(/\s+/), groups = []; for (let k = 0; k < w.length;) { let n = 1; while (n < 3 && k + n < w.length && !/[.?!:,]$/.test(w[k + n - 1]) && (w.slice(k, k + n + 1).join(' ').length <= 20)) n++; if (w.length - k - n === 1 && !/[.?!:,]$/.test(w[k + n - 1])) n++; groups.push(w.slice(k, k + n)); k += n; }
  let used = 0; const total = w.join(' ').length + 1;
  return { ...l, groups: groups.map(g => { const from = l.start + (l.end - l.start) * used / total; used += g.join(' ').length + 1; return { words: g, from, to: l.start + (l.end - l.start) * used / total }; }) };
});
function draw(now, a, title) {
  const c = document.getElementById('c').getContext('2d'), W = 1080, H = 1920;
  const L = [...lines].reverse().find(l => now >= l.from) || lines[0], host = L.who === 'H';
  const amp = now >= L.start && now < L.end ? L.env[Math.floor((now - L.start) * 20)] || 0 : 0;
  // camera: push in on whoever talks, gentle handheld drift
  const k = Math.min(1, Math.max(0, now - L.from) / 1.2), ease = 1 - Math.pow(1 - k, 3), creep = Math.min(.05, Math.max(0, now - L.from) * .006);
  const Z = 1.04 + (host ? .03 : .09) * ease + creep, fx = host ? 560 : 960, fy = host ? 900 : 1330;
  c.save(); c.translate(fx + Math.sin(now * .9) * 3, fy + Math.cos(now * 1.3) * 3); c.scale(Z, Z); c.translate(-fx, -fy); c.drawImage(photo, 0, 0, W, H);
  if (!host) { // glow around the mascot while it talks
    const g = c.createRadialGradient(935, 1385, 60, 935, 1385, 270 + amp * 80); g.addColorStop(0, `rgba(34,230,200,${.12 + amp * .35})`); g.addColorStop(1, 'rgba(34,230,200,0)');
    c.globalCompositeOperation = 'lighter'; c.fillStyle = g; c.fillRect(550, 1000, 530, 780); c.globalCompositeOperation = 'source-over';
    for (let i = 0; i < 3; i++) { const p = (now * 1.4 + i / 3) % 1; c.strokeStyle = `rgba(120,255,230,${(1 - p) * amp})`; c.lineWidth = 8; c.lineCap = 'round'; c.beginPath(); c.arc(935, 1385, 165 + p * 90, Math.PI * .85, Math.PI * 1.15); c.stroke(); }
  }
  c.restore();
  c.textAlign = 'center'; c.textBaseline = 'middle';
  // title
  c.font = '900 76px Inter'; const size = Math.min(76, 76 * 980 / c.measureText(title).width); c.font = `900 ${size}px Inter`;
  c.lineWidth = 14; c.lineJoin = 'round'; c.strokeStyle = 'rgba(5,10,25,.85)'; c.strokeText(title, W / 2, 230); c.fillStyle = '#ffd54a'; c.fillText(title, W / 2, 230);
  // speech bubble
  const g = [...L.groups].reverse().find(g => now >= g.from);
  if (g && now < L.end + .25) {
    const text = g.words.join(' '), pop = Math.min(1, (now - g.from) / .14), s = .82 + .18 * pop + Math.sin(pop * Math.PI) * .08;
    c.font = '900 70px Inter'; const fs = Math.min(70, 70 * 760 / c.measureText(text).width); c.font = `900 ${fs}px Inter`;
    const w = c.measureText(text).width + 90, h = 140, cx = host ? 560 : Math.min(700, W - w / 2 - 40), cy = host ? 470 : 1110;
    c.save(); c.translate(cx, cy); c.scale(s, s); c.shadowColor = 'rgba(0,0,0,.45)'; c.shadowBlur = 30; c.shadowOffsetY = 10;
    c.fillStyle = host ? '#fffdf5' : '#22d3b6'; c.beginPath(); c.roundRect(-w / 2, -h / 2, w, h, 42); c.fill();
    const tx = host ? 0 : Math.min(w / 2 - 60, 880 - cx);
    c.beginPath(); c.moveTo(tx - 28, h / 2 - 2); c.lineTo(tx + (host ? 0 : 18), h / 2 + 40); c.lineTo(tx + 28, h / 2 - 2); c.fill();
    c.shadowColor = 'transparent'; c.fillStyle = '#10162a'; c.fillText(text, 0, 4); c.restore();
  }
  // speaker tag and progress
  const tag = host ? 'Жүргізуші' : 'Claude (AI) жауап береді';
  c.font = '700 36px Inter'; const tw = c.measureText(tag).width + 60;
  c.fillStyle = 'rgba(8,12,26,.8)'; c.beginPath(); c.roundRect(W / 2 - tw / 2, 1790, tw, 70, 35); c.fill(); c.fillStyle = host ? '#ffb08f' : '#5cf0d6'; c.fillText(tag, W / 2, 1826);
  c.fillStyle = '#ffd54a'; c.fillRect(0, 1906, W * (now - a) / (lines.at(-1).to - a), 14);
  return document.getElementById('c').toDataURL('image/jpeg', .92).split(',')[1];
}
(async () => {
  const b = await chromium.launch(), p = await b.newPage();
  await p.setContent('<canvas id=c width=1080 height=1920></canvas><img id=photo style="display:none"><div style="font-family:Inter;font-weight:900">ҚӘ</div>');
  await p.evaluate(async src => { photo.src = src; await photo.decode(); await document.fonts.ready; }, 'data:image/png;base64,' + fs.readFileSync(img).toString('base64'));
  await p.addScriptTag({ content: `const lines = ${JSON.stringify(lines)};\n${draw.toString()}` });
  const ff = spawn('ffmpeg', ['-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-', '-ss', String(a), '-t', String(z - a), '-i', `${dir}/voice.wav`,
    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-maxrate', '3M', '-bufsize', '6M', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-15:TP=-1.5', '-ar', '44100', '-c:a', 'aac', '-shortest', '-movflags', '+faststart', `${dir}/${name}.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = 0; f < (z - a) * FPS; f++) { const jpg = Buffer.from(await p.evaluate(([n, a, t]) => draw(n, a, t), [a + f / FPS, a, title]), 'base64'); if (!ff.stdin.write(jpg)) await new Promise(r => ff.stdin.once('drain', r)); }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close(); console.log('done', Math.round(z - a), 's');
})();
