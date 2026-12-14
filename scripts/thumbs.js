import fs from "node:fs";
import { createHash } from "node:crypto";
import sharp from "sharp";
const products = JSON.parse(fs.readFileSync("data/products.json", "utf8"));
const dir = "public/thumbs/";
fs.mkdirSync(dir, { recursive: true });
const cache = ".thumb-cache/";
fs.mkdirSync(cache, { recursive: true });
let done = 0,
  failed = 0,
  seen = 0;
const map = {};
const hosts = new Set();
async function worker() {
  while (products.length) {
    const item = products.shift();
    if (!item.image || Date.now() - Date.parse(item.checked) > 36 * 3600000)
      continue;
    const u = new URL(item.image);
    if (
      u.protocol !== "https:" ||
      !u.hostname.includes(".") ||
      /^[0-9.]+$/.test(u.hostname)
    )
      continue;
    const name =
      createHash("sha256").update(item.image).digest("hex").slice(0, 20) +
      ".webp";
    try {
      if (fs.existsSync("seed/" + name))
        fs.copyFileSync("seed/" + name, dir + name);
      else if (fs.existsSync(cache + name))
        fs.copyFileSync(cache + name, dir + name);
      if (!fs.existsSync(dir + name)) {
        const res = await fetch(u, { signal: AbortSignal.timeout(12000) });
        if (!res.ok || Number(res.headers.get("content-length")) > 15000000)
          throw Error(res.status);
        const buf = Buffer.from(await res.arrayBuffer());
        const img = sharp(buf, { limitInputPixels: 32000000 });
        const m = await img.metadata();
        if (m.width < 95 || m.height < 95) throw Error("small");
        await img
          .resize({
            width: 540,
            height: 740,
            fit: "inside",
            withoutEnlargement: true,
          })
          .webp({ quality: 81 })
          .toFile(dir + name);
        done++;
        await new Promise((f) => setTimeout(f, 180));
      }
      if (!fs.existsSync(cache + name))
        fs.copyFileSync(dir + name, cache + name);
      map[item.id] = name;
      seen++;
    } catch (e) {
      if (!hosts.has(u.hostname)) {
        console.warn("Fotoğraf", u.hostname, e.message);
        hosts.add(u.hostname);
      }
      failed++;
    }
  }
}
await Promise.all(Array.from({ length: 5 }, () => worker()));
fs.writeFileSync("public/thumbs/list.json", JSON.stringify(map));
const active = new Set(Object.values(map));
for (const folder of [cache, dir])
  for (const name of fs.readdirSync(folder)) {
    if (/^[a-f0-9]{20}\.webp$/.test(name) && !active.has(name))
      fs.unlinkSync(folder + name);
  }
console.log({ seen, done, failed });
