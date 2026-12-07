// Admin API for personalised email image templates. Same passcode as the demo builder (DEMO_PASSCODE).
// GET                -> list templates (built-in defaults + saved)
// GET ?slug=x        -> one template
// POST {slug,name,kind,params,images:{photo,logo}, preview, testName}
//                    -> preview: returns a JPEG without saving; otherwise saves and purges the CDN cache
// DELETE ?slug=x     -> remove the saved version (the built-in default, if any, takes over again)
import { purgeCache } from "@netlify/functions";
import { createHash } from "node:crypto";
import { store, render, getTemplate } from "../lib/pimg-render.mjs";

const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "content-type": "application/json", "cache-control": "no-store" } });
const cleanSlug = (s) => String(s || "").toLowerCase().trim().replace(/[^a-z0-9-]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40);
const tagFor = (origin, slug) => `<img src="${origin}/api/pimg/${slug}?name={{contact.first_name}}" alt="Thank you" style="max-width:100%;height:auto" />`;

async function defaults(origin) {
  try { const r = await fetch(new URL("/images/pimg/templates/index.json", origin)); return r.ok ? await r.json() : []; } catch { return []; }
}

// data:image/...;base64 -> stored blob, returns "blob:<key>"
async function saveImage(slug, kind, dataUrl) {
  const m = /^data:image\/(png|jpe?g|webp);base64,(.+)$/i.exec(dataUrl || "");
  if (!m) throw new Error("Images must be PNG, JPG or WEBP");
  const buf = Buffer.from(m[2], "base64");
  if (buf.length > 4.5e6) throw new Error("Image too large (max 4.5 MB)");
  const key = `img/${slug}-${kind}-${createHash("sha1").update(buf).digest("hex").slice(0, 12)}`;
  await store().set(key, buf);
  return "blob:" + key;
}

export default async (req) => {
  const pass = process.env.DEMO_PASSCODE;
  if (!pass) return json({ error: "DEMO_PASSCODE is not set in Netlify." }, 500);
  if (req.headers.get("x-demo-key") !== pass) return json({ error: "Wrong passcode." }, 401);
  const url = new URL(req.url), origin = url.origin, s = store();

  if (req.method === "GET") {
    const asset = url.searchParams.get("asset");
    if (asset) {
      if (!/^img\/[a-z0-9-]+$/.test(asset)) return json({ error: "Bad asset" }, 400);
      const ab = await s.get(asset, { type: "arrayBuffer" });
      return ab ? new Response(ab, { headers: { "content-type": "image/*", "cache-control": "private, max-age=86400" } }) : json({ error: "Not found" }, 404);
    }
    const slug = cleanSlug(url.searchParams.get("slug"));
    if (slug) {
      const t = await getTemplate(slug, origin);
      return t ? json({ ...t, slug, tag: tagFor(origin, slug) }) : json({ error: "Not found" }, 404);
    }
    const out = new Map();
    for (const d of await defaults(origin)) out.set(d.slug, { ...d, source: "default" });
    const { blobs } = await s.list({ prefix: "t/" });
    for (const b of blobs) {
      const t = await s.get(b.key, { type: "json" });
      if (t) out.set(t.slug, { slug: t.slug, name: t.name, kind: t.kind, updated: t.updated, source: "custom" });
    }
    const templates = [...out.values()].sort((a, b) => (a.name || a.slug).localeCompare(b.name || b.slug))
      .map((t) => ({ ...t, url: `${origin}/api/pimg/${t.slug}?name=Christopher`, tag: tagFor(origin, t.slug) }));
    return json({ templates });
  }

  if (req.method === "POST") {
    let body;
    try { body = await req.json(); } catch { return json({ error: "Bad request" }, 400); }
    const slug = cleanSlug(body.slug);
    if (!slug) return json({ error: "Give the template a client slug, e.g. powers" }, 400);
    const kind = body.kind === "card" ? "card" : "photo";
    const params = { ...(body.params || {}) };
    const images = body.images || {};
    try {
      if (body.preview) {
        // preview uses uploaded images inline, without storing anything
        for (const k of ["photo", "logo"]) if (images[k]) params[k] = images[k];
        if (!params.photo) return json({ error: "Upload a photo first" }, 400);
        const out = await render({ kind, params }, origin, body.testName ?? "Christopher");
        return new Response(out, { headers: { "content-type": "image/jpeg", "cache-control": "no-store" } });
      }
      for (const k of ["photo", "logo"]) if (images[k]) params[k] = await saveImage(slug, k, images[k]);
      if (!params.photo) return json({ error: "Upload a photo first" }, 400);
      const t = { slug, name: String(body.name || slug).slice(0, 80), kind, params, updated: new Date().toISOString() };
      await render(t, origin, "Test"); // make sure it renders before saving
      await s.setJSON("t/" + slug, t);
      try { await purgeCache({ tags: ["pimg-" + slug] }); } catch (e) { console.error("purge", e); }
      return json({ ok: true, slug, url: `${origin}/api/pimg/${slug}?name=Christopher`, tag: tagFor(origin, slug) });
    } catch (e) {
      return json({ error: e.message || "Failed" }, 500);
    }
  }

  if (req.method === "DELETE") {
    const slug = cleanSlug(url.searchParams.get("slug"));
    await s.delete("t/" + slug);
    try { await purgeCache({ tags: ["pimg-" + slug] }); } catch {}
    return json({ ok: true });
  }
  return json({ error: "Method not allowed" }, 405);
};

export const config = { path: "/api/pimg-admin" };
