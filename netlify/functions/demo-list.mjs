// Read-only list of demo sites for the SFS Admin dashboard (names, links, build time, address).
// The demo pages themselves are already public links; this only lists them. Building and deleting stay passcode-protected.
import { getStore } from "@netlify/blobs";

export default async () => {
  const index = (await getStore({ name: "demos", consistency: "strong" }).get("_index", { type: "json" })) || [];
  const demos = index.map((d) => ({ slug: d.slug, name: d.name, address: d.address || "", built: d.built, seconds: d.seconds || null, url: `https://serviceflowsystems.cloud/demo/${d.slug}` }));
  return new Response(JSON.stringify(demos), { headers: { "content-type": "application/json", "cache-control": "no-store" } });
};

export const config = { path: "/api/demo-list" };
