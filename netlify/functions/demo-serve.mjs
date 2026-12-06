import { getStore } from "@netlify/blobs";

export default async (req) => {
  const slug = new URL(req.url).pathname.replace(/^\/demo\/?/, "").replace(/\/+$/, "").toLowerCase();
  if (!slug || !/^[a-z0-9-]{1,80}$/.test(slug)) return new Response("Not found", { status: 404 });
  const html = await getStore({ name: "demos", consistency: "strong" }).get(slug);
  if (!html) return new Response("This demo doesn't exist (or was deleted).", { status: 404, headers: { "content-type": "text/plain; charset=utf-8" } });
  return new Response(html, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "public, max-age=300", "x-robots-tag": "noindex, nofollow" } });
};

export const config = { path: "/demo/*" };
