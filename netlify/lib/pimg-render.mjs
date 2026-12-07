// Shared renderer for personalised email images (used by pimg.mjs and pimg-admin.mjs).
// A template is { name, kind: "photo" | "card", params }. Presets turn params into layers,
// layers are drawn with sharp, and text is drawn as vector paths from bundled fonts.
import sharp from "sharp";
import opentype from "opentype.js";
import { getStore } from "@netlify/blobs";

export const store = () => getStore({ name: "pimg", consistency: "strong" });
const mem = new Map(); // warm-instance cache for immutable assets (fonts, static images, hashed blob images)

async function loadBuffer(origin, src) {
  if (mem.has(src)) return mem.get(src);
  let buf;
  if (src.startsWith("blob:")) {
    const ab = await store().get(src.slice(5), { type: "arrayBuffer" });
    if (!ab) throw new Error("missing image " + src);
    buf = Buffer.from(ab);
  } else if (src.startsWith("data:")) {
    return Buffer.from(src.split(",")[1], "base64");
  } else {
    const res = await fetch(new URL(src, origin));
    if (!res.ok) throw new Error(`asset ${src} ${res.status}`);
    buf = Buffer.from(await res.arrayBuffer());
  }
  mem.set(src, buf);
  return buf;
}

async function loadFont(origin, weight) {
  const key = "font:" + weight;
  if (mem.has(key)) return mem.get(key);
  const buf = await loadBuffer(origin, `/images/pimg/fonts/os-${weight}.woff`);
  const f = opentype.parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));
  mem.set(key, f);
  return f;
}

export function cleanName(raw) {
  let n = String(raw || "").trim();
  if (!n || /[{}<>]|^(null|undefined|n\/a|na|unknown|customer|client|friend|-+)$/i.test(n)) return "";
  n = n.split(/\s+/)[0].replace(/[^\p{L}'\-.]/gu, "").slice(0, 16);
  if (n.length > 1 && (n === n.toUpperCase() || n === n.toLowerCase())) n = n[0].toUpperCase() + n.slice(1).toLowerCase();
  return n;
}

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const hex = (c, d) => (/^#[0-9a-f]{6}$/i.test(c || "") ? c : d);

// ---------- presets ----------
// photo: an owner/staff photo with a name box. params.box is in fractions of the image (0..1).
// card: a work photo with a dark fade, the logo top-left and "Thanks, {name}!" bottom-left.
export async function expand(t, origin) {
  const p = t.params || {};
  const color = hex(p.color, "#2563eb");
  if (t.kind === "photo") {
    const meta = await sharp(await loadBuffer(origin, p.photo)).metadata();
    const w = 520, h = Math.min(700, Math.round((w * meta.height) / meta.width));
    const b = p.box || { x: 0.1, y: 0.62, w: 0.8, h: 0.13 };
    const box = { x: Math.round(b.x * w), y: Math.round(b.y * h), w: Math.round(b.w * w), h: Math.round(b.h * h) };
    return {
      w, h, layers: [
        { type: "image", src: p.photo, x: 0, y: 0, w, h, fit: "cover", position: "top" },
        { type: "rect", ...box, fill: hex(p.boxFill, "#ffffff"), opacity: p.boxOpacity ?? 0.95, stroke: "#d4d4d4", radius: 4 },
        { type: "text", text: p.line || "{name}!", fallback: p.fallback || "Thank You!", ...box, pad: 0.04, size: Math.round(box.h * 0.66), color, weight: p.weight || 600, align: "center" },
      ],
    };
  }
  // card
  const w = 600, h = 400;
  const layers = [
    { type: "image", src: p.photo, x: 0, y: 0, w, h, fit: "cover", position: "centre" },
    { type: "rect", x: 0, y: 0, w, h, gradient: ["rgba(0,0,0,0.45)", "rgba(0,0,0,0.10)", "rgba(0,0,0,0.82)"] },
  ];
  if (p.logo) layers.push({ type: "image", src: p.logo, x: 28, y: 24, w: 210, h: 78, fit: "contain", position: "left" });
  layers.push(
    { type: "rect", x: 32, y: 262, w: 56, h: 6, fill: color, radius: 3 },
    { type: "text", text: p.line || "Thanks, {name}!", fallback: p.fallback || "Thank You!", x: 32, y: 276, w: 536, h: 64, size: 50, color: "#ffffff", weight: 800, align: "left" },
    { type: "text", text: p.sub || (p.biz ? `From all of us at ${p.biz}` : ""), x: 32, y: 340, w: 536, h: 34, size: 20, color: "#ffffffd9", weight: 600, align: "left" },
  );
  return { w, h, layers };
}

// ---------- drawing ----------
function textPath(font, layer, value) {
  const pad = (layer.pad || 0) * layer.w;
  let size = layer.size;
  while (font.getAdvanceWidth(value, size) > layer.w - pad * 2 && size > 12) size -= 1;
  const width = font.getAdvanceWidth(value, size);
  const x = layer.align === "center" ? layer.x + (layer.w - width) / 2 : layer.x + pad;
  const capH = (((font.tables.os2 && font.tables.os2.sCapHeight) || font.unitsPerEm * 0.71) / font.unitsPerEm) * size;
  const y = layer.y + layer.h / 2 + capH / 2;
  return font.getPath(value, x, y, size).toPathData(2);
}

function rgba(c) {
  const m = /^#([0-9a-f]{6})([0-9a-f]{2})?$/i.exec(c || "");
  if (!m) return { fill: c, op: 1 };
  return { fill: "#" + m[1], op: m[2] ? parseInt(m[2], 16) / 255 : 1 };
}

export async function render(t, origin, rawName) {
  const spec = await expand(t, origin);
  const name = cleanName(rawName);
  const composites = [];
  let svg = "", defs = "", gi = 0;
  const flushSvg = () => {
    if (!svg) return;
    composites.push({ input: Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${spec.w}" height="${spec.h}"><defs>${defs}</defs>${svg}</svg>`), top: 0, left: 0 });
    svg = ""; defs = "";
  };
  for (const L of spec.layers) {
    if (L.type === "image") {
      if (!L.src) continue;
      flushSvg();
      const img = await sharp(await loadBuffer(origin, L.src))
        .resize(Math.round(L.w), Math.round(L.h), {
          fit: L.fit === "contain" ? "inside" : "cover",
          position: L.position === "top" ? "top" : "centre",
          withoutEnlargement: L.fit === "contain",
        })
        .png().toBuffer({ resolveWithObject: true });
      const dy = L.fit === "contain" ? Math.round((L.h - img.info.height) / 2) : 0;
      composites.push({ input: img.data, top: Math.round(L.y) + dy, left: Math.round(L.x) });
    } else if (L.type === "rect") {
      let fill;
      if (L.gradient) {
        const id = "g" + gi++;
        const stops = L.gradient.map((c, i) => `<stop offset="${(i / (L.gradient.length - 1)) * 100}%" stop-color="${esc(c)}"/>`).join("");
        defs += `<linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">${stops}</linearGradient>`;
        fill = `url(#${id})`;
      } else fill = esc(L.fill);
      svg += `<rect x="${L.x}" y="${L.y}" width="${L.w}" height="${L.h}" rx="${L.radius || 0}" fill="${fill}" fill-opacity="${L.opacity ?? 1}"${L.stroke ? ` stroke="${esc(L.stroke)}"` : ""}/>`;
    } else if (L.type === "text") {
      let value = L.text || "";
      if (value.includes("{name}")) value = name ? value.replaceAll("{name}", name) : (L.fallback ?? value.replaceAll("{name}", ""));
      if (!value.trim()) continue;
      const font = await loadFont(origin, L.weight || 600);
      const c = rgba(L.color);
      svg += `<path d="${textPath(font, L, value)}" fill="${c.fill}" fill-opacity="${c.op}"/>`;
    }
  }
  flushSvg();
  const base = sharp({ create: { width: spec.w, height: spec.h, channels: 3, background: "#111111" } });
  return base.composite(composites).jpeg({ quality: 85, mozjpeg: true }).toBuffer();
}

// Look up a template: a saved (custom) one first, then the built-in default in the repo.
export async function getTemplate(slug, origin) {
  const custom = await store().get("t/" + slug, { type: "json" });
  if (custom) return { ...custom, source: "custom" };
  const res = await fetch(new URL(`/images/pimg/templates/${slug}.json`, origin));
  if (res.ok) return { ...(await res.json()), source: "default" };
  return null;
}
