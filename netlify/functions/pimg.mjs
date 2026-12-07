// Personalised email images (our own replacement for Nifty Images).
// Usage in GHL: <img src="https://serviceflowsystems.cloud/api/pimg/<client>?name={{contact.first_name}}" />
// Templates are made in the demo builder (/demo-builder.html) or are built-in defaults in /images/pimg/templates.
// Renders are cached on Netlify's CDN per URL and purged by tag when a template is saved.
import { render, getTemplate } from "../lib/pimg-render.mjs";

export default async (req) => {
  const url = new URL(req.url);
  const slug = (url.pathname.split("/").filter(Boolean).pop() || "").toLowerCase().replace(/\.(jpe?g|png)$/, "").replace(/[^a-z0-9-]/g, "");
  let t;
  try { t = await getTemplate(slug, url.origin); } catch { t = null; }
  if (!t) return new Response("unknown template", { status: 404 });
  try {
    const out = await render(t, url.origin, url.searchParams.get("name"));
    return new Response(out, {
      headers: {
        "content-type": "image/jpeg",
        "access-control-allow-origin": "*",
        "x-pimg-v": "3",
        "content-disposition": `inline; filename="${slug}.jpg"`,
        "cache-control": "public, max-age=3600",
        "netlify-cdn-cache-control": "public, durable, max-age=31536000",
        "netlify-cache-tag": `pimg,pimg-${slug}`,
      },
    });
  } catch (e) {
    console.error("pimg", slug, e);
    // never show a broken image in an email: fall back to the template's plain photo
    const photo = t.params && t.params.photo;
    if (photo && !photo.startsWith("blob:")) return Response.redirect(new URL(photo, url.origin).href, 302);
    return new Response("error", { status: 500 });
  }
};

export const config = { path: "/api/pimg/:id" };
