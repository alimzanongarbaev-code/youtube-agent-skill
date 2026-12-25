// Runs inside the page. D = {total, lines, chapters}; wide = 1920x1080, else 1080x1920 (Shorts).
function draw(now, wide) {
  const cv = document.getElementById('c'), c = cv.getContext('2d'), W = wide ? 1920 : 1080, H = wide ? 1080 : 1920;
  if (cv.width !== W) { cv.width = W; cv.height = H; }
  const L = [...D.lines].reverse().find(l => now >= l.from) || D.lines[0];
  const speaking = now >= L.start && now < L.end, amp = speaking ? L.env[Math.floor((now - L.start) * 20)] || 0 : 0;
  const hA = L.who === 'H' ? amp : 0, cA = L.who === 'C' ? amp : 0, thinking = L.who === 'C' && now < L.start;
  const age = now - L.chFrom, pop = k => { const x = Math.max(0, Math.min(1, (age - 1.6 - k) / .45)); return x === 0 ? 0 : 1 + Math.sin(x * Math.PI) * .25 - (1 - x); };
  const rr = (x, y, w, h, r, f) => { c.fillStyle = f; c.beginPath(); c.roundRect(x, y, w, h, r); c.fill(); };
  const dot = (x, y, r, f, ry = r) => { c.fillStyle = f; c.beginPath(); c.ellipse(x, y, Math.max(0, r), Math.max(0, ry), 0, 0, 7); c.fill(); };
  const line = (pts, col, w) => { c.strokeStyle = col; c.lineWidth = w; c.lineCap = c.lineJoin = 'round'; c.beginPath(); pts.forEach((p, i) => i ? c.lineTo(...p) : c.moveTo(...p)); c.stroke(); };
  const txt = (s, x, y, size, f, w = 800) => { c.font = `${w} ${size}px Inter`; c.fillStyle = f; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(s, x, y); };
  const at = (x, y, s, fn) => { if (s <= 0) return; c.save(); c.translate(x, y); c.scale(s, s); fn(); c.restore(); };
  const blink = o => (now + o) % 4.3 < .15;
  const bubble = (x, y, w, h, col) => { rr(x, y, w, h, h / 3, col); c.fillStyle = col; c.beginPath(); c.moveTo(x + w * .2, y + h - 5); c.lineTo(x + w * .15, y + h + 45); c.lineTo(x + w * .4, y + h - 5); c.fill(); };
  const person = (x, y, r, col) => { dot(x, y, r, col); rr(x - r * 1.5, y + r * 1.1, r * 3, r * 2, r, col); };
  const shield = () => { c.fillStyle = '#22d3b6'; c.beginPath(); c.moveTo(0, -90); c.lineTo(80, -55); c.quadraticCurveTo(75, 60, 0, 100); c.quadraticCurveTo(-75, 60, -80, -55); c.fill(); line([[-32, 0], [-8, 28], [38, -28]], '#0b1020', 18); };

  // one animated picture per chapter, drawn around (0,0) in a 500x440 box
  function art() {
    const bob = Math.sin(now * 2.4) * 8, ch = L.ch;
    if (ch === 'СҰХБАТ') {
      at(-90, -40 + bob, pop(0), () => { bubble(-130, -90, 250, 160, '#ff8a5c'); txt('?', -5, -10, 110, '#fff'); });
      at(100, 70 - bob, pop(.5), () => { bubble(-120, -80, 240, 150, '#22d3b6'); txt('!', 0, -5, 110, '#0b1020'); });
    } else if (ch === 'СЕН КІМСІҢ?') {
      at(0, 0, pop(0), () => { rr(-90, -90, 180, 180, 30, '#3a4a72'); txt('AI', 0, 4, 84, '#22d3b6');
        for (let i = -1; i <= 1; i++) for (const [dx, dy] of [[0, 1], [0, -1], [1, 0], [-1, 0]]) { const x = dx ? dx * 90 : i * 55, y = dy ? dy * 90 : i * 55; line([[x, y], [x + dx * 75, y + dy * 75]], '#8b98b8', 9); const p = (now * .9 + i * .3 + dx * .2 + dy * .4 + 3) % 1; dot(x + dx * 75 * p, y + dy * 75 * p, 9, '#ffd54a'); } });
    } else if (ch === 'ӨТІРІК АЙТАСЫҢ БА?') {
      at(0, -20 + bob, pop(0), () => { rr(-140, -170, 280, 340, 24, '#f4f6fb'); for (let i = 0; i < 6; i++) rr(-105, -130 + i * 48, i % 2 ? 160 : 210, 18, 9, i === 2 ? '#ff5f57' : '#b8c2da'); });
      const x = Math.sin(now * 1.3) * 110, y = -35 + Math.cos(now * 1.7) * 60;
      at(x, y, pop(.6), () => { dot(0, 0, 80, 'rgba(34,211,182,.25)'); c.strokeStyle = '#22d3b6'; c.lineWidth = 16; c.beginPath(); c.arc(0, 0, 80, 0, 7); c.stroke(); line([[58, 58], [120, 120]], '#22d3b6', 24); });
      at(150, -150, pop(2), () => { dot(0, 0, 52, '#ff5f57'); txt('?', 0, 4, 70, '#fff'); });
    } else if (ch === 'МЕНІҢ ОРНЫМДЫ АЛАСЫҢ БА?') {
      at(0, 60, pop(0), () => { rr(-110, -20 + bob, 220, 150, 22, '#c98a4b'); c.strokeStyle = '#c98a4b'; c.lineWidth = 18; c.strokeRect(-45, -60 + bob, 90, 40); rr(-110, 30 + bob, 220, 16, 0, '#8a5a2b'); });
      at(-140, -120 - bob, pop(.7), () => { person(0, -20, 40, '#ff8a5c'); txt('шешім', 0, 120, 38, '#fff'); });
      at(140, -120 + bob, pop(1.3), () => { dot(0, -10, 55, '#22d3b6'); txt('AI', 0, -6, 48, '#0b1020'); txt('көмек', 0, 120, 38, '#fff'); });
    } else if (ch === 'СЕЗІМІҢ БАР МА?') {
      const beat = 1 + Math.max(0, Math.sin(now * 5)) * .12;
      at(0, 0, pop(0) * beat, () => { c.fillStyle = '#ff5f7e'; c.beginPath(); c.moveTo(0, 130); c.bezierCurveTo(-220, -10, -130, -180, 0, -70); c.bezierCurveTo(130, -180, 220, -10, 0, 130); c.fill(); txt('?', 0, 0, 130, '#fff'); });
    } else if (ch === 'ҚҰПИЯ САҚТАЙСЫҢ БА?') {
      at(0, 10 + bob, pop(0), () => { c.strokeStyle = '#c9d0e0'; c.lineWidth = 34; c.beginPath(); c.arc(0, -40, 75, Math.PI, 0); c.lineTo(75, 20); c.moveTo(-75, -40); c.lineTo(-75, 20); c.stroke(); rr(-130, -5, 260, 200, 34, '#ffd54a'); dot(0, 75, 28, '#0b1020'); rr(-12, 80, 24, 65, 10, '#0b1020'); });
      ['пароль', 'карта', 'код'].forEach((w, i) => at(-170 + i * 170, -190, pop(1 + i * .6), () => { rr(-75, -30, 150, 60, 30, '#ff5f57'); txt(w, 0, 2, 32, '#fff'); }));
    } else if (ch === 'AI-МЕН АЛДАУ') {
      at(0, 0, pop(0), () => { c.save(); c.rotate(Math.sin(now * 30) * ((now % 2) < .8 ? .07 : 0)); rr(-105, -180, 210, 360, 36, '#27324d'); rr(-90, -160, 180, 320, 22, '#0b1020'); dot(0, -60, 45, '#8b98b8'); txt('?', 0, -56, 56, '#0b1020'); txt('«Ақша жібер!»', 0, 35, 25, '#fff'); dot(-42, 110, 28, '#ff5f57'); dot(42, 110, 28, '#28c840'); c.restore(); });
      at(165, -130, pop(1), () => { c.fillStyle = '#ffd54a'; c.beginPath(); c.moveTo(0, -65); c.lineTo(70, 55); c.lineTo(-70, 55); c.fill(); txt('!', 0, 14, 72, '#0b1020', 900); });
      at(-175, 110, pop(9), () => at(0, 0, .8, shield));
    } else if (ch === 'ҚАЗАҚША БІЛЕСІҢ БЕ?') {
      ['Ә', 'Ғ', 'Қ', 'Ң', 'Ө', 'Ұ', 'Ү', 'Һ', 'І'].forEach((s, i) => at(-150 + (i % 3) * 150, -140 + Math.floor(i / 3) * 140 + Math.sin(now * 3 + i) * 10, pop(i * .18), () => { rr(-55, -55, 110, 110, 24, i % 2 ? '#22d3b6' : '#2b64d9'); txt(s, 0, 4, 66, '#fff'); }));
    } else if (ch === 'НЕ ІСТЕЙ АЛМАЙСЫҢ?') {
      at(0, 0, pop(0), () => { c.strokeStyle = '#8b98b8'; c.lineWidth = 16; c.beginPath(); c.moveTo(-190, 0); c.quadraticCurveTo(0, -190, 190, 0); c.quadraticCurveTo(0, 190, -190, 0); c.stroke(); dot(Math.sin(now * 1.5) * 40, 0, 50, '#c9d0e0'); });
      at(0, 0, pop(.8), () => line([[-160, 150], [160, -150]], '#ff5f57', 30));
    } else {
      ['Кім', 'Не керек', 'Шектеу', 'Түрі'].forEach((s, i) => at(0, -165 + i * 110, pop(i * .9), () => { rr(-200, -45, 400, 90, 26, '#1f2942'); dot(-150, 0, 28, '#22d3b6'); line([[-163, 0], [-153, 11], [-135, -12]], '#0b1020', 8); txt(s, 30, 2, 42, '#fff'); }));
    }
  }
  function host() {      // centred at (0,0) = middle of the face
    const hy = Math.sin(now * 1.6) * 4 - hA * 9;
    rr(-210, 130 + hy, 420, 270, 130, '#e8663d'); rr(-38, 80 + hy, 76, 90, 20, '#d99a6c');
    dot(0, -25 + hy, 140, '#2b1c17', 148); dot(0, hy, 118, '#eab084', 130);
    c.fillStyle = '#2b1c17'; c.beginPath(); c.ellipse(0, -90 + hy, 122, 62, -.08, Math.PI, 0); c.fill();
    for (const x of [-45, 45]) { blink(0) ? rr(x - 17, -12 + hy, 34, 6, 3, '#2b1c17') : dot(x + (cA || thinking ? 5 : 0), -10 + hy, 13, '#2b1c17'); rr(x - 24, -48 + hy - hA * 10, 48, 9, 5, '#2b1c17'); }
    if (hA > .08) dot(0, 68 + hy, 24 + hA * 10, '#7a2e24', 4 + hA * 30); else { c.strokeStyle = '#7a2e24'; c.lineWidth = 9; c.beginPath(); c.arc(0, 30 + hy, 50, .7, 2.44); c.stroke(); }
    const wave = L.ch === 'СҰХБАТ' || L.text.includes('Рақмет');
    if (wave) { const a = Math.sin(now * 8) * .25; line([[150, 220], [215 + a * 60, 80]], '#e8663d', 50); dot(225 + a * 90, 45, 34, '#eab084'); }
  }
  function bot() {       // centred at (0,0) = middle of the body
    const cy = Math.sin(now * 2.1) * 14 - cA * 14;
    dot(0, 300, 170 - cy, 'rgba(0,0,0,.35)', 22);
    at(0, cy, 1, () => {
      rr(-210, -170, 420, 340, 90, '#22d3b6'); c.fillStyle = '#22d3b6'; c.beginPath(); c.moveTo(-130, 150); c.lineTo(-165, 248); c.lineTo(-30, 165); c.fill();
      for (const x of [-80, 80]) blink(2) ? rr(x - 30, -38, 60, 10, 5, '#0b1020') : dot(x + (hA ? -7 : 0), -32 - (thinking ? 12 : 0), 30, '#0b1020', 34);
      if (cA > .08) dot(0, 70, 40 + cA * 18, '#0b1020', 8 + cA * 52); else { c.strokeStyle = '#0b1020'; c.lineWidth = 16; c.beginPath(); c.arc(0, 20, 80, .7, 2.44); c.stroke(); }
      const s = 34 + Math.sin(now * 3) * 6; c.fillStyle = '#ffd54a'; c.beginPath();
      for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4 + now, r = i % 2 ? s / 3 : s; c.lineTo(200 + Math.cos(a) * r, -180 + Math.sin(a) * r); } c.fill();
      if (thinking) for (let i = 0; i < 3; i++) dot(-55 + i * 55, -220 + Math.sin(now * 8 - i) * 10, 16, '#fff');
    });
  }
  function subtitles(x, y, w, h, size, max) {
    c.font = `700 ${size}px Inter`;
    const words = L.text.split(/\s+/), rows = [[]];
    for (const s of words) { const r = rows[rows.length - 1]; if (r.length && c.measureText([...r, s].join(' ')).width > w - 100) rows.push([s]); else r.push(s); }
    const p = Math.max(0, Math.min(1, (now - L.start) / (L.end - L.start))), chars = p * L.text.length;
    let used = 0, shown = 0; for (const s of words) { if (used <= chars && now >= L.start) shown++; used += s.length + 1; }
    let seen = 0, page = 0; rows.forEach((r, i) => { if (shown > seen) page = Math.floor(i / max); seen += r.length; });
    const col = L.who === 'H' ? '#ff8a5c' : '#22d3b6';
    rr(x, y, w, h, 30, 'rgba(8,12,26,.92)'); rr(x + 40, y - 28, 270, 56, 28, col); txt(L.who === 'H' ? 'Жүргізуші' : 'Claude (AI)', x + 175, y + 1, 31, '#0b1020');
    let k = rows.slice(0, page * max).flat().length;
    const view = rows.slice(page * max, page * max + max);
    view.forEach((r, i) => { c.font = `700 ${size}px Inter`; let px = x + (w - c.measureText(r.join(' ')).width) / 2; for (const s of r) { c.textAlign = 'left'; c.textBaseline = 'middle'; c.fillStyle = k++ < shown ? (k === shown ? '#ffd54a' : '#fff') : '#4d5a7a'; c.fillText(s, px, y + h / 2 + (i - (view.length - 1) / 2) * size * 1.45); px += c.measureText(s + ' ').width; } });
  }
  const g = c.createRadialGradient(W / 2, H * .25, 100, W / 2, H / 2, H); g.addColorStop(0, '#22406f'); g.addColorStop(1, '#0b1020'); c.fillStyle = g; c.fillRect(0, 0, W, H);
  for (let i = 0; i < 50; i++) dot((i * 397 + now * (8 + i % 5 * 3)) % (W + 40) - 20, (i * 211) % H, 2 + i % 3, 'rgba(160,200,255,.22)');
  const card = age >= 0 && age < 1.6;
  if (wide) {
    // slow push-in towards whoever is talking
    const k = Math.min(1, Math.max(0, now - L.from) / Math.max(4, L.end - L.from)), z = 1 + k * .07, fx = L.who === 'H' ? 420 : 1500;
    c.save(); c.translate(fx, 560); c.scale(z, z); c.translate(-fx, -560);
    rr(-100, 700, 2120, 480, 0, '#121a2e'); at(410, 370, 1, host); at(1510, 420, 1, bot); at(960, 440, 1, art);
    rr(100, 700, 1720, 34, 17, '#3a2f55');
    for (const [x, a] of [[660, hA], [1260, cA]]) { rr(x - 6, 620, 12, 82, 6, '#8b98b8'); rr(x - 26, 562, 52, 82, 26, a > .08 ? '#ffd54a' : '#c9d0e0'); }
    c.restore();
    txt('AI-дың өзінен сұхбат', 960, 52, 32, '#9fb0d4', 600); txt(L.ch, 960, 120, 54, '#ffd54a', 900);
    subtitles(90, 790, 1740, 255, 46, 3);
  } else {
    txt('AI-дың өзінен сұхбат', 540, 140, 40, '#9fb0d4', 600);
    c.font = '900 64px Inter'; txt(L.ch, 540, 240, Math.min(64, 64 * 1000 / c.measureText(L.ch).width), '#ffd54a', 900);
    at(540, 565, 1.15, art);
    at(270, 1070, .88, host); at(810, 1110, .82, bot);
    rr(0, 1330, 1080, 600, 0, '#121a2e'); rr(30, 1330, 1020, 26, 13, '#3a2f55');
    subtitles(50, 1420, 980, 340, 52, 3);
  }
  if (card) { const x = age < .25 ? -W * (1 - age / .25) : age > 1.35 ? W * (age - 1.35) / .25 : 0; c.save(); c.translate(x, 0); rr(0, 0, W, H, 0, '#22d3b6'); c.font = '900 90px Inter'; txt(L.ch, W / 2, H / 2, Math.min(90, 90 * (W - 100) / c.measureText(L.ch).width), '#0b1020', 900); c.restore(); }
  return cv.toDataURL('image/jpeg', .9).split(',')[1];
}
