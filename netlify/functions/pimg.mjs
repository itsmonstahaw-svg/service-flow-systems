// Personalised email images (our own replacement for Nifty Images).
// Usage in GHL: <img src="https://serviceflowsystems.cloud/api/pimg/powers?name={{contact.first_name}}" />
// Draws the contact's name onto the client's base photo and returns a JPEG.
// Text is drawn as vector paths from a bundled font, so no system fonts are needed.
// Results are cached on Netlify's CDN per URL, so each name is only rendered once.
import sharp from "sharp";
import opentype from "opentype.js";

const TEMPLATES = {
  powers: {
    base: "/images/pimg/powers.jpg", // 517x657
    font: "/images/pimg/opensans-600.woff",
    box: { x: 54, y: 432, w: 389, h: 87, fill: "#eeeeee", stroke: "#d4d4d4", radius: 3 },
    color: "#2214c9",
    maxSize: 58,
    suffix: "!",
    fallback: "Thank You",
  },
};

const cache = new Map(); // per warm instance: base images and fonts

async function asset(origin, path, kind) {
  const key = origin + path;
  if (cache.has(key)) return cache.get(key);
  const res = await fetch(origin + path);
  if (!res.ok) throw new Error(`asset ${path} ${res.status}`);
  const buf = Buffer.from(await res.arrayBuffer());
  const val = kind === "font" ? opentype.parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength)) : buf;
  cache.set(key, val);
  return val;
}

function cleanName(raw, fallback) {
  let n = String(raw || "").trim();
  // unfilled merge tags, placeholders and junk fall back
  if (!n || /[{}<>]|^(null|undefined|n\/a|na|unknown|customer|-+)$/i.test(n)) return fallback;
  n = n.split(/\s+/)[0]; // first word only
  n = n.replace(/[^\p{L}'\-.]/gu, "");
  if (!n) return fallback;
  n = n.slice(0, 16);
  // fix ALL CAPS / all lower
  if (n.length > 1 && (n === n.toUpperCase() || n === n.toLowerCase())) n = n[0].toUpperCase() + n.slice(1).toLowerCase();
  return n;
}

function textSvg(t, font, text) {
  const { box } = t;
  const padX = box.w * 0.04;
  let size = t.maxSize;
  const fit = () => font.getAdvanceWidth(text, size);
  while (fit() > box.w - padX * 2 && size > 14) size -= 1;
  const width = fit();
  const x = box.x + (box.w - width) / 2;
  // centre on cap height so it sits visually in the middle
  const capH = ((font.tables.os2 && font.tables.os2.sCapHeight) || font.unitsPerEm * 0.71) / font.unitsPerEm * size;
  const y = box.y + box.h / 2 + capH / 2;
  const d = font.getPath(text, x, y, size).toPathData(2);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${box.x + box.w + 2}" height="${box.y + box.h + 2}">
<rect x="${box.x + 0.5}" y="${box.y + 0.5}" width="${box.w - 1}" height="${box.h - 1}" rx="${box.radius}" fill="${box.fill}" stroke="${box.stroke}"/>
<path d="${d}" fill="${t.color}"/></svg>`;
}

export default async (req) => {
  const url = new URL(req.url);
  const id = url.pathname.split("/").filter(Boolean).pop();
  const t = TEMPLATES[id];
  if (!t) return new Response("unknown template", { status: 404 });
  try {
    const [base, font] = await Promise.all([asset(url.origin, t.base), asset(url.origin, t.font, "font")]);
    const name = cleanName(url.searchParams.get("name"), t.fallback);
    const text = name + (t.suffix || "");
    const overlay = Buffer.from(textSvg(t, font, text));
    const out = await sharp(base)
      .composite([{ input: overlay, top: 0, left: 0 }])
      .jpeg({ quality: 85, mozjpeg: true })
      .toBuffer();
    return new Response(out, {
      headers: {
        "content-type": "image/jpeg",
        "cache-control": "public, max-age=86400",
        "netlify-cdn-cache-control": "public, durable, max-age=31536000",
      },
    });
  } catch (e) {
    // never show a broken image in an email: send the plain base photo
    try {
      return Response.redirect(url.origin + t.base, 302);
    } catch {
      return new Response("error", { status: 500 });
    }
  }
};

export const config = { path: "/api/pimg/:id" };
