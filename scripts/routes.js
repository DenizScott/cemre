import fs from "node:fs";
import sharp from "sharp";
import { createHash } from "node:crypto";
let template = fs.readFileSync("dist/index.html", "utf8");
for (const [slug, name] of Object.entries({
  urunler: "Ürünler",
  kodlar: "İndirim kodları",
  markalar: "Markalar",
  avmler: "İstanbul AVM rehberi",
  favoriler: "Favoriler",
  kampanyalar: "Kampanyalar",
  "": "İndirimler",
})) {
  const dir = "dist/indirimler/" + slug;
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(
    dir + "/index.html",
    template.replace("VİTRİN — İndirimler", "VİTRİN — " + name),
  );
}
for (const n of [192, 512])
  await sharp("public/v.svg", { density: 600 })
    .resize(n)
    .png()
    .toFile("dist/app-" + n + ".png");
fs.writeFileSync("dist/.nojekyll", "");
const hash = createHash("sha256").update(template).digest("hex").slice(0, 10);
fs.writeFileSync(
  "dist/sw.js",
  fs.readFileSync("scripts/sw.js", "utf8").replace("BUILD_ID", hash),
);
