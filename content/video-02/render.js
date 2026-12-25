// node render.js <work dir> : long video plus three Shorts, from timing.json and voice.wav
const fs = require('fs'), { spawn } = require('child_process'), { chromium } = require('playwright');
const dir = process.argv[2], D = JSON.parse(fs.readFileSync(`${dir}/timing.json`)), FPS = 15;
const span = name => { const i = D.chapters.findIndex(c => c[1].startsWith(name)); return [D.chapters[i][0], D.chapters[i + 1]?.[0] ?? D.total]; };
const jobs = [['video-02', 0, D.total, true], ['short-1-otirik', ...span('ӨТІРІК'), false], ['short-2-zhumys', ...span('МЕНІҢ'), false], ['short-3-aldau', ...span('AI-МЕН'), false],
  ...[['4-kimsin','СЕН'],['5-sezim','СЕЗІМ'],['6-qupiya','ҚҰПИЯ'],['7-qazaqsha','ҚАЗАҚША'],['8-almaidy','НЕ ІСТЕЙ'],['9-kenes','КЕҢЕС']].map(([n, c]) => ['more-' + n, ...span(c), false])];
(async () => {
  const b = await chromium.launch(), p = await b.newPage();
  await p.setContent('<canvas id=c></canvas><div style="font-family:Inter;font-weight:900">ҚӘ</div>'); await p.evaluate(() => document.fonts.ready);
  await p.addScriptTag({ content: `const D = ${JSON.stringify(D)};\n` + fs.readFileSync('draw.js', 'utf8') });
  for (const [name, a, z, wide] of jobs.filter(j => !process.argv[3] || j[0].startsWith(process.argv[3]))) {
    const ff = spawn('ffmpeg', ['-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-', '-ss', String(a), '-t', String(z - a), '-i', `${dir}/voice.wav`,
      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '28', '-maxrate', '450k', '-bufsize', '2000k', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-15:TP=-1.5', '-ar', '44100', '-c:a', 'aac', '-b:a', '96k', '-shortest', '-movflags', '+faststart', `${dir}/${name}.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = 0; f < (z - a) * FPS; f++) {
      const jpg = Buffer.from(await p.evaluate(([n, w]) => draw(n, w), [a + f / FPS, wide]), 'base64');
      if (!ff.stdin.write(jpg)) await new Promise(r => ff.stdin.once('drain', r));
    }
    ff.stdin.end(); await new Promise(r => ff.on('close', r)); console.log('done', name, Math.round(z - a), 's');
  }
  await b.close();
  const mmss = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
  fs.writeFileSync('description.md', `# Сипаттама: AI-дың өзінен сұхбат алдым\n\nAI қателесе ме, жұмысты тартып ала ма, алаяқтардан қалай қорғанамыз? Claude-тан сұрадық. Жауаптарды Claude жазған, кейіпкерлер анимациялық, дауыстар синтезделген.\n\n${D.chapters.map(c => `${mmss(c[0])} ${c[1]}`).join('\n')}\n\nДауыс: Piper, ISSAI Kazakh TTS деректері (CC BY 4.0), https://github.com/IS2AI/Kazakh_TTS\n`);
})();
