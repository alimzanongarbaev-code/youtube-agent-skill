const fs = require('fs'), { chromium } = require('playwright');
const scenes = require('./scenes.js'), out = process.argv[2];
const WPS = 2.0;                       // 120 words a minute
const DOC = ['ПӘТЕРДІ ЖАЛҒА АЛУ КЕЛІСІМІ (ойдан алынған үлгі)','1. Жалға беруші пәтерді 12 ай мерзімге береді.','2. Жалға алушы пәтерді таза ұстайды және мүлікке ұқыпты қарайды.','3. Ай сайынғы ақы әр айдың 5-іне дейін төленеді.','4. Кешіккен әр күн үшін 1% өсімпұл есептеледі.','5. Коммуналдық төлемдерді жалға алушы төлейді.','6. Үй жануарын ұстауға жалға берушінің келісімі керек.','7. Көшетін болса, 30 күн бұрын жазбаша ескертеді.','8. Депозит бір айлық ақыға тең.'];
const page = `<meta charset=utf-8><style>
*{box-sizing:border-box}body{margin:0;width:1920px;height:1080px;overflow:hidden;background:#0b1020;color:#e8edf7;font-family:Inter,sans-serif}
#win{position:absolute;left:90px;top:50px;width:1740px;height:980px;background:#141b2e;border-radius:24px;overflow:hidden;border:2px solid #27324d}
#bar{height:76px;background:#1b2338;display:flex;align-items:center;gap:14px;padding:0 30px;font-size:28px;font-weight:600}
#bar i{width:18px;height:18px;border-radius:9px;background:#ff5f57}#bar i+i{background:#febc2e}#bar i+i+i{background:#28c840;margin-right:20px}
#bar small{margin-left:auto;color:#8b98b8;font-size:22px;font-weight:400}
#body{position:absolute;top:76px;left:0;right:0;bottom:170px;overflow:hidden;padding:24px 90px}
.u{margin:0 0 22px auto;width:fit-content;max-width:1200px;background:#2b64d9;padding:20px 30px;border-radius:24px;font-size:34px;line-height:1.4;white-space:pre-wrap}
.ai{font-size:33px;line-height:1.42;margin-bottom:26px;max-width:1500px}.ai p{margin:0 0 10px}
table{border-collapse:collapse;font-size:30px;margin-bottom:14px}td,th{border:2px solid #2f3b5a;padding:7px 24px;text-align:left}th{background:#22304f}s{color:#8b98b8}
#input{position:absolute;left:90px;right:90px;bottom:28px;min-height:114px;border:2px solid #3a4a72;border-radius:28px;background:#1b2338;padding:22px 130px 22px 32px;font-size:31px;line-height:1.4;white-space:pre-wrap}
#send{position:absolute;right:116px;bottom:53px;width:64px;height:64px;border-radius:32px;background:#22d3b6;color:#0b1020;font-size:40px;text-align:center;line-height:62px;font-weight:900}
.ph{color:#66738f}.cur{display:inline-block;width:3px;height:34px;background:#22d3b6;vertical-align:-6px}
h1{font-size:72px;margin:50px 0 46px}.it{font-size:48px;background:#1f2942;border-radius:20px;padding:20px 40px;margin-bottom:18px;width:fit-content;min-width:900px}
.cols{display:flex;gap:40px;margin-top:40px}.col{flex:1;background:#1f2942;border-radius:24px;padding:40px;font-size:36px;line-height:1.5;border:4px solid #22d3b6}.col.bad{border-color:#ff5f57}
.col h2{margin:0 0 20px;font-size:48px}.col em{display:block;color:#9fb0d4;margin-bottom:30px}
.doc{background:#f4f6fb;color:#151b2b;border-radius:16px;padding:30px 60px;font-size:34px;line-height:1.9}mark{background:#ffd54a}
</style><div id=win><div id=bar><i></i><i></i><i></i><span id=t></span><small>Демонстрация · мысал жауаптар</small></div><div id=body></div><div id=input></div><div id=send>↑</div></div>`;
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.setContent(page); await p.evaluate(() => document.fonts.ready);
  const frames = []; let n = 0, clock = 0, chat = [], title = '', chapter = '';
  const chapters = [], voice = [];
  async function shot(body, input, dur, scroll = true) {
    await p.evaluate(([title, body, input, scroll]) => {
      t.textContent = title; const el = document.getElementById('body'), box = document.getElementById('input'), send = document.getElementById('send');
      box.style.display = send.style.display = input === null ? 'none' : ''; el.style.bottom = '0px';
      if (input !== null) { box.innerHTML = input || '<span class=ph>Сұрағыңызды жазыңыз…</span>'; el.style.bottom = (box.offsetHeight + 46) + 'px'; }
      el.innerHTML = body; el.scrollTop = scroll ? el.scrollHeight : 0;
    }, [title, body, input, scroll]);
    const f = `${out}/f${String(n++).padStart(5, '0')}.jpg`;
    await p.screenshot({ path: f, type: 'jpeg', quality: 90 }); frames.push([f, dur]); clock += dur;
  }
  const mmss = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
  for (const sc of scenes) {
    const start = clock, dur = sc.s.split(/\s+/).length / WPS + 1.2;
    if (sc.ch) { chapter = sc.ch; chapters.push(`${mmss(start)} ${sc.ch}`); }
    title = chapter;
    const left = () => Math.max(1, start + dur - clock);
    if (sc.q) {
      if (!sc.keep) chat = [];
      const chars = [...sc.q], typing = Math.min(chars.length * 0.09, dur * (sc.slow ? 0.6 : 0.35)), step = 3;
      await shot(chat.join(''), '', 0.8);
      for (let i = step; i < chars.length + step; i += step)
        await shot(chat.join(''), chars.slice(0, i).join('') + '<span class=cur></span>', typing / Math.ceil(chars.length / step));
      chat.push(`<div class=u>${sc.q}</div>`);
      await shot(chat.join('') + '<div class=ai>●●●</div>', '', 0.8);
      const reveal = Math.min(sc.a.length * 0.8, left() * 0.5), parts = [];
      // reveal tables row by row
      for (const a of sc.a) {
        if (a.startsWith('<table>')) { const rows = a.slice(7, -8).split('</tr>').filter(Boolean); for (let i = 1; i <= rows.length; i++) parts.push(['<table>' + rows.slice(0, i).join('</tr>') + '</tr></table>', true]); }
        else parts.push([a, false]);
      }
      let done = '';
      for (let i = 0; i < parts.length; i++) {
        const [h, isT] = parts[i];
        await shot(chat.join('') + `<div class=ai>${done}${h}</div>`, '', reveal / sc.a.length * (isT ? 0.35 : 1));
        if (!isT || !parts[i + 1]?.[1]) done += h;
      }
      chat.push(`<div class=ai>${done}</div>`);
      await shot(chat.join(''), '', left());
    } else if (sc.card) {
      const c = sc.card;
      for (let i = 1; i <= c.items.length; i++)
        await shot(`<h1>${c.title}</h1>` + c.items.slice(0, i).map(x => `<div class=it>${x}</div>`).join(''), null,
          i < c.items.length ? (c.step ? dur * 0.7 / c.items.length : 1) : left(), false);
    } else if (sc.cols) {
      for (let i = 1; i <= 2; i++)
        await shot('<div class=cols>' + sc.cols.slice(0, i).map(c => `<div class="col ${c.bad ? 'bad' : ''}"><h2>${c.bad ? '✕' : '✓'} ${c.h}</h2><em>${c.q}</em>${c.b.join('<br>')}</div>`).join('') + (i < 2 ? '<div style="flex:1"></div>' : '') + '</div>', null, i < 2 ? dur * 0.35 : left(), false);
    } else {
      const lines = DOC.map((l, i) => sc.doc && [3, 4, 7].includes(i) ? `<mark>${l}</mark>` : l);
      await shot(`<div class=doc>${lines.join('<br>')}</div>`, null, dur, false);
    }
    voice.push([start, clock, chapter, sc.s]);
  }
  await b.close();
  fs.writeFileSync(`${out}/list.txt`, frames.map(([f, d]) => `file '${f}'\nduration ${d.toFixed(3)}`).join('\n') + `\nfile '${frames.at(-1)[0]}'\n`);
  const ts = s => { const ms = Math.round(s * 1000); return new Date(ms).toISOString().slice(11, 23).replace('.', ','); };
  fs.writeFileSync(`${out}/voice.srt`, voice.map(([a, z, , s], i) => `${i + 1}\n${ts(a)} --> ${ts(z)}\n${s}\n`).join('\n'));
  fs.writeFileSync('voiceover.md', `# Дыбыстау мәтіні: 1-видео\n\nВидеоны қосып қойып, әр бөлікті көрсетілген уақыттан бастап оқыңыз. Қарқын: минутына шамамен 120 сөз. Ерте бітірсеңіз, келесі уақытты күтіңіз.\n\n` +
    voice.map(([a, z, , s]) => `### ${mmss(a)} – ${mmss(z)}\n\n${s}\n`).join('\n') +
    `\n---\n\n## Видео сипаттамасы\n\nAI-дан пайдалы жауап алу үшін қалай сұрау керек: бес күнделікті тапсырма және дайын үлгі. Экрандағы чат пен жауаптар — демонстрациялық мысалдар.\n\nҮлгі: Мен [кіммін]. Маған [қандай нәтиже] керек. Менде [шектеу] бар. Жауапты [қандай түрде] бер. Бірдеңе жетіспесе, алдымен менен сұра.\n\n${chapters.join('\n')}\n`);
  console.log('frames', n, 'length', mmss(clock));
})();
