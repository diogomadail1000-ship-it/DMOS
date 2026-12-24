// Gera o vídeo do DMOS: desenha cada fotograma de scene.html no Chromium e junta-os com o ffmpeg.
// Uso: node video/render.js [PASTA_DE_SAIDA] [PÁGINA] [NOME]
//   node video/render.js video/out                                -> dmos-mare.mp4 (apresentação)
//   node video/render.js video/out tutorial.html dmos-tutorial    -> dmos-tutorial.mp4
//   node video/render.js video/out short.html dmos-short          -> dmos-short.mp4 (vertical)
const { chromium } = require("playwright");
const { spawn, execFileSync } = require("child_process");
const path = require("path");

const FPS = 30;
const outDir = path.resolve(process.argv[2] || "video/out");
const here = __dirname;
const pageFile = process.argv[3] || "scene.html";
const name = process.argv[4] || "dmos-mare";

(async () => {
  require("fs").mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  page.on("pageerror", (e) => console.error("Erro na página:", e.message));
  await page.goto("file://" + path.join(here, pageFile));
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(500);
  // A página pode pedir outro tamanho (por exemplo 1080x1920 para Shorts) e outro andamento da música.
  const size = await page.evaluate(() => window.SIZE || [1920, 1080]);
  await page.setViewportSize({ width: size[0], height: size[1] });
  const bar = await page.evaluate(() => window.MUSIC_BAR || 4);
  const total = await page.evaluate(() => window.TOTAL);
  if (!total) {
    console.error("A página não tem nada para gerar (por exemplo, faltam as medições do comparativo).");
    await browser.close();
    process.exit(1);
  }

  const music = path.join(outDir, name + "-musica.wav");
  execFileSync("python3", [path.join(here, "music.py"), String(total), music, String(bar)], { stdio: "inherit" });

  const video = path.join(outDir, name + ".mp4");
  const ff = spawn("ffmpeg", [
    "-y", "-loglevel", "error",
    "-f", "image2pipe", "-framerate", String(FPS), "-c:v", "mjpeg", "-i", "-",
    "-i", music,
    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-r", String(FPS),
    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
    video,
  ], { stdio: ["pipe", "inherit", "inherit"] });

  // Vários navegadores desenham fotogramas ao mesmo tempo. Cada fotograma só depende do instante, e
  // são entregues ao ffmpeg pela ordem certa.
  const frames = Math.round(total * FPS);
  const workers = Math.max(1, Math.min(4, require("os").cpus().length - 1));
  const others = await Promise.all(Array.from({ length: workers - 1 }, async () => {
    const b = await chromium.launch();
    const p = await b.newPage({ viewport: { width: size[0], height: size[1] } });
    p.on("pageerror", (e) => console.error("Erro na página:", e.message));
    await p.goto("file://" + path.join(here, pageFile));
    await p.evaluate(() => document.fonts.ready);
    await p.waitForTimeout(500);
    return p;
  }));
  const pages = [page, ...others];
  for (let i = 0; i < frames; i += workers) {
    const bufs = await Promise.all(pages.slice(0, frames - i).map(async (p, k) => {
      await p.evaluate((t) => window.seek(t), (i + k) / FPS);
      return p.screenshot({ type: "jpeg", quality: 95 });
    }));
    for (const buf of bufs) if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once("drain", r));
    if (i % (150 * workers) === 0) console.log(`fotograma ${i}/${frames}`);
  }
  await Promise.all(others.map((p) => p.context().browser().close()));
  ff.stdin.end();
  await new Promise((r) => ff.on("close", r));

  // Miniatura para o YouTube (1280x720; nos vídeos verticais, 1080x1920).
  await page.evaluate(() => window.thumbnail());
  const thumb = path.join(outDir, name + "-miniatura.png");
  if (size[0] > size[1]) {
    const big = path.join(outDir, name + "-miniatura-1920.png");
    await page.screenshot({ path: big });
    execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", big, "-vf", "scale=1280:720:flags=lanczos", thumb]);
    require("fs").unlinkSync(big);
  } else {
    await page.screenshot({ path: thumb });
  }

  await browser.close();
  console.log("Feito:", video);
})();
