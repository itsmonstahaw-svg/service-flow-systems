// Builds a pitch demo site from a Google Maps link, Place ID, phone number or "Business name, city".
// Needs Netlify env vars: GOOGLE_PLACES_KEY (Places API (New)) and DEMO_PASSCODE.
import { getStore } from "@netlify/blobs";

const PLACES = "https://places.googleapis.com/v1";
const FIELDS = [
  "id", "displayName", "formattedAddress", "addressComponents", "nationalPhoneNumber", "websiteUri",
  "rating", "userRatingCount", "regularOpeningHours", "primaryType", "primaryTypeDisplayName", "types",
  "photos", "editorialSummary", "googleMapsUri", "location", "reviews",
].join(",");

const COLORS = {
  blue: "#3366e6", navy: "#1f3a8a", green: "#16a34a", orange: "#ea580c", red: "#dc2626", gray: "#475569",
};

// Default services per trade. Matched against Google's category name.
const TRADES = [
  { k: /hvac|air condition|heating|furnace/i, trade: "Heating & Air Conditioning", color: "blue",
    services: ["AC Repair", "AC Replacement", "Furnace Repair", "Furnace Replacement", "Heat Pump Installation", "HVAC Maintenance"] },
  { k: /plumb|drain|water heater/i, trade: "Plumbing", color: "blue",
    services: ["Leak Repair", "Drain Cleaning", "Water Heater Repair", "Water Heater Installation", "Toilet & Faucet Repair", "Repiping"] },
  { k: /electric/i, trade: "Electrical Services", color: "orange",
    services: ["Electrical Repairs", "Panel Upgrades", "Lighting Installation", "EV Charger Installation", "Outlets & Switches", "Ceiling Fans"] },
  { k: /roof/i, trade: "Roofing", color: "red",
    services: ["Roof Repair", "Roof Replacement", "Storm Damage", "Roof Inspections", "Gutters", "Leak Repair"] },
  { k: /auto body|collision/i, trade: "Auto Body & Collision Repair", color: "red",
    services: ["Collision Repair", "Dent Repair", "Paint & Refinishing", "Bumper Repair", "Frame Straightening", "Insurance Claims"] },
  { k: /detail|car wash/i, trade: "Auto Detailing", color: "navy",
    services: ["Full Detail", "Interior Detail", "Exterior Detail", "Paint Correction", "Ceramic Coating", "Pet Hair Removal"] },
  { k: /mechanic|auto repair|car repair|tire|brake|transmission/i, trade: "Auto Repair", color: "red",
    services: ["Engine Diagnostics", "Brake Repair", "Oil Changes", "Suspension Repair", "Battery & Electrical", "AC & Heating Repair"] },
  { k: /paint/i, trade: "Painting", color: "orange",
    services: ["Interior Painting", "Exterior Painting", "Cabinet Painting", "Drywall Repair", "Deck & Fence Staining", "Commercial Painting"] },
  { k: /landscap|lawn|tree|garden/i, trade: "Landscaping & Lawn Care", color: "green",
    services: ["Lawn Mowing", "Landscape Design", "Mulch & Planting", "Tree & Shrub Trimming", "Irrigation", "Seasonal Cleanups"] },
  { k: /clean|maid|janitor/i, trade: "Cleaning Services", color: "blue",
    services: ["House Cleaning", "Deep Cleaning", "Move In / Move Out", "Office Cleaning", "Post-Construction Cleaning", "Recurring Cleaning"] },
  { k: /pest|extermin/i, trade: "Pest Control", color: "green",
    services: ["General Pest Control", "Termite Treatment", "Rodent Control", "Bed Bugs", "Mosquito Control", "Inspections"] },
  { k: /handyman|remodel|contractor|construction|carpent/i, trade: "Home Repair & Remodeling", color: "navy",
    services: ["Kitchen Remodeling", "Bathroom Remodeling", "Drywall & Painting", "Flooring", "Decks & Fences", "Handyman Repairs"] },
  { k: /groom|pet/i, trade: "Pet Grooming", color: "orange",
    services: ["Full Groom", "Bath & Brush", "Nail Trims", "De-shedding", "Puppy Grooming", "Teeth Cleaning"] },
];

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const slugify = (s) => String(s).toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 60) || "business";
const json = (obj, status = 200) => new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json" } });

async function resolveInput(input) {
  const s = input.trim();
  if (/^ChIJ[\w-]{10,}$/.test(s)) return { placeId: s };
  if (!/^https?:\/\//i.test(s)) return { text: s }; // phone number or "Business name, city"
  let url = s;
  for (let i = 0; i < 6; i++) {
    const u = new URL(url);
    const pid = u.searchParams.get("query_place_id") || u.searchParams.get("place_id");
    if (pid) return { placeId: pid };
    const m = u.pathname.match(/\/maps\/place\/([^/]+)/);
    if (m) {
      const name = decodeURIComponent(m[1].replace(/\+/g, " "));
      const at = url.match(/@(-?\d+\.\d+),(-?\d+\.\d+)/) || url.match(/!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)/);
      return { text: name, lat: at ? +at[1] : null, lng: at ? +at[2] : null };
    }
    const q = u.searchParams.get("q");
    if (q && u.hostname.includes("google")) return { text: q };
    const r = await fetch(url, { redirect: "manual", headers: { "user-agent": "Mozilla/5.0" } });
    const loc = r.headers.get("location");
    if (!loc) {
      // Some share links land on an HTML page; look for a maps/place URL inside it.
      const body = await r.text();
      const inner = body.match(/https:\/\/www\.google\.com\/maps\/place\/[^"'\s\\]+/);
      if (inner) { url = inner[0]; continue; }
      throw new Error("Couldn't read that link. Paste the Share link from the Google Maps listing.");
    }
    url = new URL(loc, url).toString();
  }
  throw new Error("That link redirected too many times.");
}

async function places(path, key, init = {}) {
  const r = await fetch(PLACES + path, { ...init, headers: { "X-Goog-Api-Key": key, ...(init.headers || {}) } });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error((d.error && d.error.message) || "Google Places error " + r.status);
  return d;
}

async function findPlace(found, key) {
  if (found.placeId) return found.placeId;
  const body = { textQuery: found.text, maxResultCount: 1 };
  if (found.lat != null) body.locationBias = { circle: { center: { latitude: found.lat, longitude: found.lng }, radius: 3000 } };
  const d = await places("/places:searchText", key, { method: "POST", headers: { "content-type": "application/json", "X-Goog-FieldMask": "places.id" }, body: JSON.stringify(body) });
  if (!d.places || !d.places.length) throw new Error("Google couldn't find that business. Try the Share link from its Maps listing.");
  return d.places[0].id;
}

async function photoUrls(photos, key, max = 10) {
  const list = (photos || []).slice(0, max);
  const out = await Promise.all(list.map(async (p) => {
    try {
      const d = await places(`/${p.name}/media?maxWidthPx=1600&skipHttpRedirect=true`, key);
      return { url: d.photoUri, by: (p.authorAttributions || []).map((a) => a.displayName).filter(Boolean).join(", ") };
    } catch { return null; }
  }));
  return out.filter((x) => x && x.url);
}

function comp(place, type) {
  const c = (place.addressComponents || []).find((a) => (a.types || []).includes(type));
  return c ? (type === "administrative_area_level_1" ? c.shortText : c.longText) : "";
}

function render(p, photos, opts) {
  const name = p.displayName?.text || "Your Business";
  const category = p.primaryTypeDisplayName?.text || (p.types || [])[0] || "";
  const trade = TRADES.find((t) => t.k.test(category) || t.k.test(name)) || { trade: category || "Local Service", color: "blue", services: ["Repairs", "Installations", "Maintenance", "Inspections", "Emergency Service", "Free Estimates"] };
  const color = COLORS[opts.color] || COLORS[trade.color] || COLORS.blue;
  const city = comp(p, "locality") || comp(p, "postal_town") || comp(p, "sublocality");
  const state = comp(p, "administrative_area_level_1");
  const where = [city, state].filter(Boolean).join(", ");
  const phone = p.nationalPhoneNumber || "";
  const tel = phone.replace(/[^\d+]/g, "");
  const rating = p.rating ? p.rating.toFixed(1) : "";
  const count = p.userRatingCount || 0;
  const img = (i) => (photos.length ? photos[i % photos.length].url : "");
  const reviews = (p.reviews || []).filter((r) => (r.text?.text || r.originalText?.text)).sort((a, b) => String(b.publishTime).localeCompare(String(a.publishTime))).slice(0, 5);
  const about = p.editorialSummary?.text
    || `${name} helps homeowners and businesses in ${city || "the area"} and nearby towns with ${trade.trade.toLowerCase()}. We show up when we say we will, explain your options in plain English, and do the job right the first time.`;
  const hours = (p.regularOpeningHours?.weekdayDescriptions || []);
  const stars = (n) => "★★★★★".slice(0, Math.round(n || 5)) + "☆☆☆☆☆".slice(0, 5 - Math.round(n || 5));
  const year = new Date().getFullYear();
  const credits = [...new Set(photos.map((x) => x.by).filter(Boolean))].slice(0, 6).join(", ");

  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(name)} | ${esc(trade.trade)}${where ? " in " + esc(where) : ""}</title>
<meta name="robots" content="noindex,nofollow"><meta name="description" content="${esc(name)}: ${esc(trade.trade)}${where ? " in " + esc(where) : ""}. Call ${esc(phone)} for a free quote.">
${img(0) ? `<meta property="og:image" content="${esc(img(0))}">` : ""}
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
:root{--c:${color};--ink:#0b1220;--muted:#64748b;--line:#e2e8f0}
*{box-sizing:border-box}body{margin:0;font-family:Inter,system-ui,sans-serif;color:var(--ink);background:#fff}
a{color:inherit}.wrap{max-width:1180px;margin:0 auto;padding:0 22px}
.demo-bar{background:#111827;color:#cbd5e1;font-size:13px;text-align:center;padding:7px 12px}
header{position:absolute;left:0;right:0;z-index:5}.nav{display:flex;align-items:center;justify-content:space-between;padding:20px 0;gap:16px}
.brand{font-family:'Archivo Black',sans-serif;color:#fff;font-size:22px;text-decoration:none;line-height:1.05}.brand small{display:block;font-family:Inter;font-weight:700;font-size:12px;letter-spacing:.12em;color:var(--c);text-transform:uppercase}
.links{display:flex;gap:26px}.links a{color:#fff;text-decoration:none;font-weight:600;font-size:15px}
.btn{display:inline-flex;align-items:center;gap:8px;background:var(--c);color:#fff;text-decoration:none;font-weight:700;padding:12px 20px;border-radius:6px;border:0;cursor:pointer;font-size:15px}
.btn.ghost{background:#fff;color:var(--c)}
.hero{position:relative;min-height:760px;display:flex;align-items:center;color:#fff;background:#0b1220 center/cover no-repeat}
.hero:before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(6,12,28,.9),rgba(6,12,28,.55))}
.hero .wrap{position:relative;display:grid;grid-template-columns:1.1fr .9fr;gap:48px;align-items:center;padding-top:110px;padding-bottom:70px}
.eyebrow{color:var(--c);font-weight:800;letter-spacing:.2em;font-size:13px;text-transform:uppercase}
h1{font-family:'Archivo Black',sans-serif;font-size:clamp(36px,5vw,58px);line-height:1.02;margin:14px 0 18px;text-transform:uppercase}h1 span{color:var(--c)}
.lead{font-size:19px;line-height:1.6;color:#e2e8f0;max-width:560px}.phone{font-size:26px;font-weight:800;color:#fff;text-decoration:none;display:inline-block;margin:22px 0}
.badge{display:inline-flex;gap:8px;align-items:center;border:1px solid rgba(255,255,255,.25);border-radius:999px;padding:9px 16px;font-weight:600;background:rgba(255,255,255,.06)}
.badge b{color:#fbbf24}
.quote{background:#0b1220;border:1px solid rgba(255,255,255,.12);border-radius:10px;padding:30px}
.quote h3{font-family:'Archivo Black',sans-serif;text-align:center;font-size:30px;margin:0 0 6px;text-transform:uppercase}.quote p{text-align:center;color:#cbd5e1;margin:0 0 20px}
.quote label{display:block;font-weight:700;font-size:14px;margin:12px 0 6px}.quote input,.quote textarea{width:100%;padding:12px;border-radius:4px;border:0;font:inherit}.quote textarea{min-height:90px}
.quote .btn{width:100%;justify-content:center;margin-top:16px;text-transform:uppercase;letter-spacing:.06em}.quote .note{font-size:12px;color:#94a3b8;margin-top:10px;text-align:center}
section{padding:90px 0}.k{color:var(--c);font-weight:800;letter-spacing:.2em;font-size:13px;text-transform:uppercase}
h2{font-family:'Archivo Black',sans-serif;font-size:clamp(30px,4vw,46px);line-height:1.08;margin:10px 0 16px}
.about{background:#0b1220 center/cover;position:relative;color:#fff}.about:before{content:"";position:absolute;inset:0;background:rgba(6,12,28,.86)}
.about .wrap{position:relative;display:grid;grid-template-columns:1fr 1fr;gap:56px;align-items:center}
.collage{position:relative;height:520px}.collage img{position:absolute;object-fit:cover;border-radius:16px;box-shadow:0 20px 50px rgba(0,0,0,.45)}
.collage .a{left:0;top:30px;width:78%;height:440px}.collage .b{right:0;top:0;width:40%;height:200px;border:5px solid #0b1220}.collage .c{right:4%;bottom:0;width:46%;height:250px;border:5px solid #0b1220}
.about h2 mark{background:var(--c);color:#0b1220;padding:0 8px}.about blockquote{margin:18px 0;padding-left:18px;border-left:3px solid var(--c);font-style:italic;color:#e2e8f0;line-height:1.7;font-size:17px}
.about p{color:#cbd5e1;line-height:1.7}.stat{border-top:1px solid rgba(255,255,255,.15);margin-top:24px;padding-top:20px}.stat b{font-size:46px;color:var(--c);display:block;font-family:'Archivo Black'}
.svc{background:#0b1220;color:#fff;padding-top:80px}.svc-head{display:flex;justify-content:space-between;align-items:end;gap:20px;flex-wrap:wrap;margin-bottom:26px}.svc-head p{color:#cbd5e1;max-width:420px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.card{position:relative;border-radius:6px;overflow:hidden;background:#1e293b;text-decoration:none;color:#fff}
.card img{width:100%;height:240px;object-fit:cover;display:block;transition:transform .4s}.card:hover img{transform:scale(1.04)}
.card div{display:flex;justify-content:space-between;align-items:center;padding:16px 18px;font-size:19px;font-weight:600;background:#111827}
.reviews{background:#f8fafc}.rv{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:18px;margin-top:28px}
.r{background:#fff;border:1px solid var(--line);border-radius:12px;padding:22px}.r .s{color:#f59e0b;letter-spacing:2px}.r p{line-height:1.65;color:#334155;margin:12px 0}.r .who{display:flex;gap:10px;align-items:center;font-weight:700}.r .who img{width:36px;height:36px;border-radius:50%}.r small{color:var(--muted);font-weight:500;display:block}
.src{font-size:13px;color:var(--muted);margin-top:16px}
.areas{display:grid;grid-template-columns:1fr 1fr;gap:40px;align-items:start}.hours{list-style:none;padding:0;margin:0}.hours li{padding:8px 0;border-bottom:1px solid var(--line)}
.map{width:100%;height:340px;border:0;border-radius:12px}
.cta{background:var(--c);color:#fff;text-align:center;padding:70px 0}.cta h2{color:#fff}.cta .btn{background:#fff;color:var(--c);font-size:18px;padding:16px 28px}
footer{background:#0b1220;color:#94a3b8;padding:40px 0;font-size:14px}footer .wrap{display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap}
.chat{position:fixed;right:22px;bottom:22px;width:60px;height:60px;border-radius:50%;background:var(--c);display:grid;place-items:center;box-shadow:0 10px 30px rgba(0,0,0,.3)}
@media (max-width:900px){.links{display:none}.hero .wrap,.about .wrap,.areas{grid-template-columns:1fr}.grid{grid-template-columns:1fr 1fr}.collage{height:400px}.collage .a{height:340px}}
@media (max-width:560px){.grid{grid-template-columns:1fr}.nav .btn{display:none}}
</style></head><body>
<div class="demo-bar">Website preview built for ${esc(name)} by Service Flow Systems</div>
<header><div class="wrap nav"><a class="brand" href="#">${esc(name)}<small>${esc(trade.trade)}</small></a>
<nav class="links"><a href="#">Home</a><a href="#services">Services</a><a href="#about">About</a><a href="#reviews">Reviews</a><a href="#contact">Contact</a></nav>
<div style="display:flex;gap:10px"><a class="btn" href="#quote">Get A Quote</a>${phone ? `<a class="btn ghost" href="tel:${esc(tel)}">${esc(phone)}</a>` : ""}</div></div></header>

<div class="hero" style="background-image:url('${esc(img(0))}')"><div class="wrap">
<div><div class="eyebrow">${esc(name)}</div><h1>${esc(trade.trade)}<br><span>${esc(where || "Near You")}</span></h1>
<p class="lead">${esc(trade.trade)} for ${esc(city || "your area")} and nearby towns. Free estimates, honest prices, and a team that picks up the phone.</p>
${phone ? `<a class="phone" href="tel:${esc(tel)}">&#9742; ${esc(phone)}</a><br>` : ""}
${rating ? `<span class="badge"><b>★ ${esc(rating)}</b> from ${count} Google review${count === 1 ? "" : "s"}</span>` : ""}</div>
<form class="quote" id="quote" onsubmit="event.preventDefault();this.querySelector('.note').textContent='This is a preview. On your live site, this goes straight to your phone.';">
<h3>Get A Quote</h3><p>Free estimate. Fast reply.</p>
<label>Full Name *</label><input placeholder="John Smith"><label>Phone Number</label><input placeholder="(555) 555-0123">
<label>What do you need? *</label><textarea placeholder="Tell us about the job and your address."></textarea>
<button class="btn" type="submit">Get A Quote</button><div class="note">Replies go straight to the owner's phone.</div></form>
</div></div>

<section class="about" id="about" style="background-image:url('${esc(img(1))}')"><div class="wrap">
<div class="collage">${img(1) ? `<img class="a" src="${esc(img(1))}" alt="${esc(name)}">` : ""}${img(2) ? `<img class="b" src="${esc(img(2))}" alt="">` : ""}${img(3) ? `<img class="c" src="${esc(img(3))}" alt="">` : ""}</div>
<div><div class="k">[ Serving ${esc(city || "local")} customers ]</div><h2>The ${esc(trade.trade.split(" ")[0].toLowerCase())} team ${esc(city || "locals")} <mark>trusts</mark></h2>
<blockquote>${esc(about)}</blockquote>
<p>Every job gets a clear price up front, clean work, and someone who explains your options. That's why customers come back and send their friends.</p>
${count ? `<div class="stat"><b>${count}+</b>GOOGLE REVIEWS${rating ? ` · ${esc(rating)} STARS` : ""}</div>` : ""}
<a class="btn" href="#quote" style="margin-top:18px">Get A Free Quote &rarr;</a></div></div></section>

<section class="svc" id="services"><div class="wrap"><div class="svc-head"><div><div class="k">What we do</div><h2>${esc(trade.trade)}<br>services</h2></div><p>The jobs ${esc(city || "local")} customers call us for most.</p></div>
<div class="grid">${trade.services.map((s, i) => `<a class="card" href="#quote">${img(i + 4) ? `<img src="${esc(img(i + 4))}" alt="${esc(s)}" loading="lazy">` : ""}<div>${esc(s)}<span>&rarr;</span></div></a>`).join("")}</div></div></section>

${reviews.length ? `<section class="reviews" id="reviews"><div class="wrap"><div class="k">Reviews</div><h2>What ${esc(city || "our")} customers say</h2>${rating ? `<p>${esc(rating)} out of 5 from ${count} Google reviews</p>` : ""}
<div class="rv">${reviews.map((r) => `<div class="r"><div class="s">${stars(r.rating)}</div><p>${esc((r.text?.text || r.originalText?.text || "").slice(0, 420))}${(r.text?.text || "").length > 420 ? "&hellip;" : ""}</p>
<div class="who">${r.authorAttribution?.photoUri ? `<img src="${esc(r.authorAttribution.photoUri)}" alt="">` : ""}<div>${esc(r.authorAttribution?.displayName || "Google user")}<small>${esc(r.relativePublishTimeDescription || "")} on Google</small></div></div></div>`).join("")}</div>
<div class="src">Reviews from Google${p.googleMapsUri ? ` · <a href="${esc(p.googleMapsUri)}" target="_blank" rel="noopener">See all on Google</a>` : ""}</div></div></section>` : ""}

<section id="contact"><div class="wrap areas"><div><div class="k">Visit or call</div><h2>${esc(name)}</h2><p>${esc(p.formattedAddress || "")}</p>
${phone ? `<p><a class="btn" href="tel:${esc(tel)}">Call ${esc(phone)}</a></p>` : ""}${hours.length ? `<ul class="hours">${hours.map((h) => `<li>${esc(h)}</li>`).join("")}</ul>` : ""}</div>
<div>${p.location ? `<iframe class="map" loading="lazy" src="https://maps.google.com/maps?q=${p.location.latitude},${p.location.longitude}&z=13&output=embed" title="Map"></iframe>` : ""}</div></div></section>

<div class="cta"><div class="wrap"><h2>Ready to get it sorted?</h2><p>Free estimates for ${esc(city || "local")} homes and businesses.</p><a class="btn" href="${phone ? "tel:" + esc(tel) : "#quote"}">${phone ? "Call " + esc(phone) : "Get A Quote"}</a></div></div>
<footer><div class="wrap"><div>&copy; ${year} ${esc(name)}${where ? " · " + esc(where) : ""}</div><div>${credits ? "Photos: " + esc(credits) + " via Google · " : ""}Preview by Service Flow Systems</div></div></footer>
<a class="chat" href="#quote" aria-label="Chat"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg></a>
</body></html>`;
}

export default async (req) => {
  const key = process.env.GOOGLE_PLACES_KEY, pass = process.env.DEMO_PASSCODE;
  if (!key || !pass) return json({ error: "Not set up yet: add GOOGLE_PLACES_KEY and DEMO_PASSCODE in Netlify." }, 500);
  if (req.headers.get("x-demo-key") !== pass) return json({ error: "Wrong passcode." }, 401);
  const store = getStore("demos");
  const url = new URL(req.url);

  if (req.method === "GET") {
    const index = (await store.get("_index", { type: "json" })) || [];
    return json({ demos: index });
  }
  if (req.method === "DELETE") {
    const slug = url.searchParams.get("slug") || "";
    await store.delete(slug);
    const index = ((await store.get("_index", { type: "json" })) || []).filter((d) => d.slug !== slug);
    await store.setJSON("_index", index);
    return json({ ok: true });
  }
  if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);

  const t0 = Date.now();
  try {
    const body = await req.json();
    const input = String(body.input || "").trim();
    if (!input) return json({ error: "Paste a Google Maps link, Place ID, phone number or business name." }, 400);
    const found = await resolveInput(input);
    const id = await findPlace(found, key);
    const p = await places(`/places/${encodeURIComponent(id)}`, key, { headers: { "X-Goog-FieldMask": FIELDS } });
    const photos = await photoUrls(p.photos, key, 10);
    const name = p.displayName?.text || "business";
    const index = (await store.get("_index", { type: "json" })) || [];
    const existing = index.find((d) => d.placeId === p.id);
    let slug = existing ? existing.slug : slugify(name);
    if (!existing) { let n = 2; const base = slug; while (index.some((d) => d.slug === slug)) slug = base + "-" + n++; }
    await store.set(slug, render(p, photos, { color: body.color }));
    const entry = { slug, placeId: p.id, name, address: p.formattedAddress || "", built: new Date().toISOString(), seconds: +((Date.now() - t0) / 1000).toFixed(1), color: body.color || "auto" };
    await store.setJSON("_index", [entry, ...index.filter((d) => d.slug !== slug)].slice(0, 500));
    return json({ ok: true, ...entry, url: `${url.origin}/demo/${slug}`, photos: photos.length, reviews: Math.min(5, (p.reviews || []).length) });
  } catch (e) {
    return json({ error: e.message || String(e) }, 400);
  }
};

export const config = { path: "/api/demo-build" };
