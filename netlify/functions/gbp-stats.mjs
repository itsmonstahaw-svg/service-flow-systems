// Public Google Business Profile stats for SFS clients, for the SFS Admin dashboard.
// Only returns public Google listing data for the fixed client list below, cached for 6 hours,
// and keeps a daily review-count history so the dashboard can show reviews gained.
// Uses the same GOOGLE_PLACES_KEY as the demo builder.
import { getStore } from "@netlify/blobs";

const PLACES = "https://places.googleapis.com/v1";
const CLIENTS = [
  { id: "air-time", query: "Air Time Mechanical, Inc. Concord CA", phone: "(925) 639-5233" },
  { id: "big-brother", query: "A Big Brother Company Middleburg Heights OH", phone: "(216) 446-1541" },
  { id: "clausers", query: "Clauser's Service Center Auburn PA", phone: "(570) 671-1237" },
  { id: "powers", place_id: "ChIJ8x819kds660RN0yanqa3NQ0", query: "Powers Mobile Detailing Service", name: "Powers Mobile Detailing Service", cid: "951868822512094263", phone: "(256) 464-1721" },
  { id: "onsite", query: "On-Site Mobile Mechanic Brook Park OH", phone: "(216) 385-9297" },
  { id: "a1", query: "A1 Auto Mobile Repair LLC Enigma GA", phone: "(229) 303-8796" },
  { id: "crusader", query: "Crusader Lighting & Electrical Morton Grove IL", phone: "(773) 808-8875" },
  { id: "exotic-bunch", query: "The Exotic Bunch Joplin MO", phone: "(417) 825-4606" },
  { id: "tri", query: "Tri Refrigeration & HVAC Houston TX", phone: "" },
];
const FIELDS = [
  "id", "displayName", "formattedAddress", "rating", "userRatingCount", "reviews", "photos",
  "regularOpeningHours", "websiteUri", "nationalPhoneNumber", "primaryTypeDisplayName",
  "googleMapsUri", "businessStatus", "editorialSummary",
].join(",");
const CACHE_HOURS = 6;
const json = (obj, status = 200) => new Response(JSON.stringify(obj), {
  status, headers: { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex" },
});

async function places(path, key, init = {}) {
  const r = await fetch(PLACES + path, { ...init, headers: { "X-Goog-Api-Key": key, ...(init.headers || {}) } });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error((d.error && d.error.message) || "Google Places error " + r.status);
  return d;
}

// A Google listing's CID (from a Maps or Search link) pins the exact listing: follow its Maps redirect to get its coordinates.
async function cidLocation(cid) {
  let url = `https://maps.google.com/?cid=${cid}`;
  for (let i = 0; i < 5; i++) {
    const r = await fetch(url, { redirect: "manual", headers: { "user-agent": "Mozilla/5.0" } });
    const loc = r.headers.get("location");
    const text = loc || (await r.text());
    const m = text.match(/@(-?\d+\.\d+),(-?\d+\.\d+)/) || text.match(/!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)/) || text.match(/center=(-?\d+\.\d+)%2C(-?\d+\.\d+)/);
    if (m) return { latitude: +m[1], longitude: +m[2] };
    if (!loc) return null;
    url = new URL(loc, url).toString();
  }
  return null;
}

async function findId(c, key) {
  if (c.place_id) return c.place_id; // service-area listings (no address) never show in text search: use the known Place ID
  const body = { textQuery: c.query, maxResultCount: 10 };
  const at = c.cid ? await cidLocation(c.cid).catch(() => null) : null;
  if (at) body.locationBias = { circle: { center: at, radius: 2000 } };
  const d = await places("/places:searchText", key, {
    method: "POST",
    headers: { "content-type": "application/json", "X-Goog-FieldMask": "places.id,places.nationalPhoneNumber,places.displayName,places.googleMapsUri" },
    body: JSON.stringify(body),
  });
  const list = d.places || [];
  const digits = (s) => String(s || "").replace(/\D/g, "");
  const byCid = c.cid && list.find((p) => String(p.googleMapsUri || "").includes(`cid=${c.cid}`));
  if (byCid) return byCid.id;
  if (c.cid) return null; // pinned listing not in Google's Places data: never fall back to a different listing
  const byName = c.name && list.find((p) => (p.displayName?.text || "").trim().toLowerCase() === c.name.toLowerCase());
  const byPhone = c.phone && list.find((p) => digits(p.nationalPhoneNumber) === digits(c.phone));
  return (byName || byPhone || list[0] || {}).id || null;
}

export default async (req) => {
  const key = process.env.GOOGLE_PLACES_KEY;
  if (!key) return json({ error: "GOOGLE_PLACES_KEY not set" }, 500);
  const store = getStore({ name: "gbp", consistency: "strong" });
  const now = new Date();
  const today = now.toISOString().slice(0, 10);

  const cached = await store.get("latest-v6", { type: "json" });
  if (cached && now - new Date(cached.builtAt) < CACHE_HOURS * 3600e3) return json(cached);

  const ids = (await store.get("ids-v4", { type: "json" })) || {};
  const rows = [];
  for (const c of CLIENTS) {
    try {
      if (!ids[c.id]) { ids[c.id] = await findId(c, key); }
      if (!ids[c.id]) { rows.push({ client_id: c.id, found: false, note: c.cid ? "This listing is not in Google's Places data yet" : "Listing not found on Google" }); continue; }
      const p = await places(`/places/${encodeURIComponent(ids[c.id])}`, key, { headers: { "X-Goog-FieldMask": FIELDS } });
      const reviews = (p.reviews || []).slice().sort((a, b) => String(b.publishTime).localeCompare(String(a.publishTime)));
      rows.push({
        client_id: c.id,
        found: true,
        place_id: p.id,
        name: p.displayName?.text || "",
        category: p.primaryTypeDisplayName?.text || "",
        status: p.businessStatus || "",
        rating: p.rating || null,
        reviews: p.userRatingCount || 0,
        newest_review: reviews[0]?.publishTime ? reviews[0].publishTime.slice(0, 10) : "",
        newest_review_ago: reviews[0]?.relativePublishTimeDescription || "",
        photos: (p.photos || []).length,
        has_hours: !!(p.regularOpeningHours && (p.regularOpeningHours.weekdayDescriptions || []).length),
        has_website: !!p.websiteUri,
        has_phone: !!p.nationalPhoneNumber,
        phone: p.nationalPhoneNumber || "",
        phone_match: !c.phone || !!c.name || String(p.nationalPhoneNumber || "").replace(/\D/g, "") === c.phone.replace(/\D/g, ""),
        has_description: !!p.editorialSummary?.text,
        website: p.websiteUri || "",
        maps_url: p.googleMapsUri || "",
        review_link: `https://search.google.com/local/writereview?placeid=${encodeURIComponent(p.id)}`,
      });
    } catch (e) {
      rows.push({ client_id: c.id, found: false, error: String(e.message || e).slice(0, 200) });
    }
  }
  await store.setJSON("ids-v4", ids);

  // Daily review-count history, kept for 400 days.
  const hist = (await store.get("history", { type: "json" })) || {};
  hist[today] = Object.fromEntries(rows.filter((r) => r.found).map((r) => [r.client_id, r.reviews]));
  const days = Object.keys(hist).sort();
  while (days.length > 400) delete hist[days.shift()];
  await store.setJSON("history", hist);
  const countOn = (cid, back) => {
    const target = new Date(now - back * 864e5).toISOString().slice(0, 10);
    const d = Object.keys(hist).sort().filter((k) => k <= target).pop();
    return d && hist[d][cid] != null ? { n: hist[d][cid], since: d } : null;
  };
  const first = Object.keys(hist).sort()[0];
  for (const r of rows) {
    if (!r.found) continue;
    const w = countOn(r.client_id, 7), m = countOn(r.client_id, 30);
    r.gained_7d = w ? r.reviews - w.n : null;
    r.gained_30d = m ? r.reviews - m.n : null;
    r.tracking_since = first;
    const recent = !!r.newest_review && (now - new Date(r.newest_review)) < 30 * 864e5;
    const checks = [
      ["hours", r.has_hours, "Add opening hours"],
      ["website", r.has_website, "Add the website link"],
      ["phone", r.has_phone && r.phone_match !== false, r.has_phone ? "Make the Google phone match the website" : "Add the phone number"],
      ["photos", r.photos >= 10, "Upload real job photos (10+)"],
      ["reviews", r.reviews >= 10, `Get to 10+ reviews (${r.reviews} now)`],
      ["rating", (r.rating || 0) >= 4.5, "Lift the rating to 4.5+ with more happy-customer reviews"],
      ["recent", recent, "Get a new review this month"],
    ];
    r.todo = checks.filter((c) => !c[1]).map((c) => c[2]);
    r.score = Math.round(checks.filter((c) => c[1]).length / checks.length * 100);
  }
  const out = { builtAt: now.toISOString(), rows };
  await store.setJSON("latest-v6", out);
  return json(out);
};

export const config = { path: "/api/gbp-stats" };
