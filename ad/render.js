// Renders ad/index.html frame by frame into ad/out/danson-ad.mp4
// Usage: node ad/render.js   (needs ffmpeg + playwright)
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const http = require('http');
const fs = require('fs');
const path = require('path');

const ROOT = __dirname, OUT = path.join(ROOT, 'out');
const FPS = 30, DURATION = 28;
fs.mkdirSync(OUT, { recursive: true });

// --- tiny static server (canvas must not be tainted by file:// images) ---
const types = { '.html': 'text/html', '.js': 'text/javascript', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.woff2': 'font/woff2' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});

// --- sound design: low drone + sub "thumps" on every cut ---
function writeAudio(file) {
  const sr = 48000, n = sr * DURATION, buf = new Float32Array(n);
  const hits = [0.6, 3.5, 9, 13, 17, 18, 19, 20, 21, 24.5];
  for (let i = 0; i < n; i++) {
    const t = i / sr;
    const fade = Math.min(1, t / 2, (DURATION - t) / 2.5);
    let v = 0.05 * fade * (Math.sin(2 * Math.PI * 55 * t) + 0.5 * Math.sin(2 * Math.PI * 82.5 * t + Math.sin(t * .7))) * (0.7 + 0.3 * Math.sin(t * .9));
    for (const h of hits) {
      const d = t - h;
      if (d >= 0 && d < 1.2) {
        const f = 38 + 70 * Math.exp(-d * 18);           // pitch drop
        v += 0.55 * Math.exp(-d * 5) * Math.sin(2 * Math.PI * f * d);
      }
    }
    buf[i] = Math.tanh(v * 1.2);
  }
  const b = Buffer.alloc(44 + n * 2);
  b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2, 4); b.write('WAVEfmt ', 8);
  b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(sr, 24);
  b.writeUInt32LE(sr * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) b.writeInt16LE(Math.round(buf[i] * 32000), 44 + i * 2);
  fs.writeFileSync(file, b);
}

(async () => {
  await new Promise(r => server.listen(0, r));
  const port = server.address().port;
  const wav = path.join(OUT, 'sound.wav');
  writeAudio(wav);

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  page.on('console', m => { if (m.type() === 'error') console.error('page:', m.text()); });
  await page.goto(`http://localhost:${port}/index.html?export`);
  await page.evaluate(() => window.ready);

  const mp4 = path.join(OUT, 'danson-ad.mp4');
  const ff = spawn('ffmpeg', ['-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-i', wav, '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-maxrate', '12M', '-bufsize', '24M', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
    '-c:a', 'aac', '-b:a', '192k', '-shortest', mp4], { stdio: ['pipe', 'ignore', 'inherit'] });

  const total = FPS * DURATION;
  for (let f = 0; f < total; f++) {
    const data = await page.evaluate(t => { window.renderFrame(t); return document.getElementById('c').toDataURL('image/jpeg', 0.95); }, f / FPS);
    const ok = ff.stdin.write(Buffer.from(data.split(',')[1], 'base64'));
    if (!ok) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 90 === 0) process.stdout.write(`frame ${f}/${total}\n`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  await browser.close(); server.close();
  fs.unlinkSync(wav);
  console.log('done:', mp4);
})();
