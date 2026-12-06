// Builds a pitch demo site from a Google Maps link, Place ID, phone number or "Business name, city".
// Needs Netlify env vars: GOOGLE_PLACES_KEY (Places API (New)) and DEMO_PASSCODE.
import { getStore } from "@netlify/blobs";

const PLACES = "https://places.googleapis.com/v1";
const FIELDS = [
  "id", "displayName", "formattedAddress", "addressComponents", "nationalPhoneNumber", "websiteUri",
  "rating", "userRatingCount", "regularOpeningHours", "currentOpeningHours", "primaryType", "primaryTypeDisplayName", "types",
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

async function nearbyTowns(p, key, city) {
  if (!p.location) return [];
  try {
    const d = await places("/places:searchNearby", key, { method: "POST", headers: { "content-type": "application/json", "X-Goog-FieldMask": "places.displayName" },
      body: JSON.stringify({ includedTypes: ["locality"], maxResultCount: 12, rankPreference: "DISTANCE", locationRestriction: { circle: { center: p.location, radius: 30000 } } }) });
    const names = (d.places || []).map((x) => x.displayName?.text).filter(Boolean);
    return [...new Set([city, ...names].filter(Boolean))].slice(0, 8);
  } catch { return city ? [city] : []; }
}

const PRAISE = [
  ["professional", /professional/i], ["on time", /on time|punctual|showed up|prompt/i], ["fair price", /fair|reasonabl|affordab|price/i],
  ["friendly", /friendly|kind|nice|courteous/i], ["knowledgeable", /knowledg|expert|explain/i], ["honest", /honest|trust/i],
  ["fast service", /fast|quick|same day|right away/i], ["highly recommend", /recommend/i], ["quality work", /quality|great job|excellent work|top.notch/i],
];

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
  const rtext = (r) => r.text?.text || r.originalText?.text || "";
  const allText = reviews.map(rtext).join(" ");
  const chips = PRAISE.map(([l, re]) => [l, (allText.match(new RegExp(re.source, "gi")) || []).length]).filter((x) => x[1]).sort((a, b) => b[1] - a[1]).slice(0, 3).map((x) => x[0]);
  const about = p.editorialSummary?.text
    || `${name} helps homeowners and businesses in ${city || "the area"} and nearby towns with ${trade.trade.toLowerCase()}. We show up when we say we will, explain your options in plain English, and do the job right the first time.`;
  const DEFAULT_HOURS = ["Monday: 8:00 AM – 5:00 PM", "Tuesday: 8:00 AM – 5:00 PM", "Wednesday: 8:00 AM – 5:00 PM", "Thursday: 8:00 AM – 5:00 PM", "Friday: 8:00 AM – 5:00 PM", "Saturday: 9:00 AM – 1:00 PM", "Sunday: Closed"];
  const hoursRaw = p.regularOpeningHours?.weekdayDescriptions || p.currentOpeningHours?.weekdayDescriptions || [];
  const hours = (hoursRaw.length ? hoursRaw : DEFAULT_HOURS).map((h) => { const i = h.indexOf(":"); return [h.slice(0, i), h.slice(i + 1).trim()]; });
  const stars = (n) => "★★★★★".slice(0, Math.round(n || 5)) + "☆☆☆☆☆".slice(0, 5 - Math.round(n || 5));
  const year = new Date().getFullYear();
  const credits = [...new Set(photos.map((x) => x.by).filter(Boolean))].slice(0, 6).join(", ");
  const towns = opts.towns && opts.towns.length ? opts.towns : (city ? [city] : []);
  const t1 = trade.trade.split(" ")[0].toLowerCase();
  const review = p.id ? `https://search.google.com/local/writereview?placeid=${encodeURIComponent(p.id)}` : (p.googleMapsUri || "#");
  const work = photos.length >= 4 ? photos.slice(0, 8) : [];
  const steps = [
    ["You call us", `Tell us what's going on and we'll set up a time that works for your schedule.`, '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>'],
    ["We inspect", `We take a proper look, find the problem, and explain what you need in plain terms.`, '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 8h6M9 12h6M9 16h4"/>'],
    ["Clear written quote", `You get a straightforward price before we start anything. No surprises.`, '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M9 15h6"/>'],
    ["Work and walkthrough", `We do the job, clean up, and show you the finished work before we go.`, '<circle cx="12" cy="12" r="10"/><path d="m8 12 3 3 5-6"/>'],
  ];
  const faqs = [
    ["Do you serve my area?", `We cover ${towns.length ? towns.slice(0, 5).join(", ") : "the local area"}${towns.length > 5 ? " and nearby towns" : ""}. Not sure? Give us a call and we'll tell you straight away.`],
    ["How soon can you come out?", `Most jobs are booked within a day or two, and we fit in urgent calls as fast as we can.`],
    ["How does pricing work?", `We look at the job first, then give you a clear written price before any work starts.`],
    ["What happens on the job?", `We turn up on time, keep the place clean, explain what we did, and make sure you're happy before we leave.`],
  ];
  const svg = (d, s = 22) => `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
  const phoneIcon = svg(steps[0][2], 18);
  const ph = phone ? `<span class="pi">${phoneIcon}</span>${esc(phone)}` : "";

  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(name)} | ${esc(trade.trade)}${where ? " in " + esc(where) : ""}</title>
<meta name="robots" content="noindex,nofollow"><meta name="description" content="${esc(name)}: ${esc(trade.trade)}${where ? " in " + esc(where) : ""}. Call ${esc(phone)} for a free quote.">
${img(0) ? `<meta property="og:image" content="${esc(img(0))}">` : ""}
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Inter:wght@400;500;600;700&family=Manrope:wght@600;800&display=swap" rel="stylesheet">
<style>
:root{--c:${color};--ink:#0b1220;--muted:#64748b;--line:#e2e8f0;--dark:#05080f}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:Inter,system-ui,sans-serif;color:var(--ink);background:#fff}
a{color:inherit}.wrap{max-width:1180px;margin:0 auto;padding:0 22px}
.demo-bar{background:#111827;color:#cbd5e1;font-size:13px;text-align:center;padding:7px 12px}
header{position:absolute;left:0;right:0;z-index:50;transition:background .25s,box-shadow .25s}
header.stuck{position:fixed;top:0;background:rgba(5,8,15,.94);backdrop-filter:blur(8px);box-shadow:0 6px 24px rgba(0,0,0,.35)}
header.stuck .nav{padding:12px 22px}
.nav{display:flex;align-items:center;justify-content:space-between;padding:20px 22px;gap:16px}
.brand{font-family:'Archivo Black',sans-serif;color:#fff;font-size:22px;text-decoration:none;line-height:1.05}.brand small{display:block;font-family:Inter;font-weight:700;font-size:12px;letter-spacing:.12em;color:var(--c);text-transform:uppercase}
.links{display:flex;gap:20px}.links a,.nav .btn{white-space:nowrap}.links a{color:#fff;text-decoration:none;font-weight:600;font-size:15px}.links a:hover{color:var(--c)}
.btn{display:inline-flex;align-items:center;gap:8px;background:var(--c);color:#fff;text-decoration:none;font-weight:700;padding:12px 20px;border-radius:6px;border:0;cursor:pointer;font-size:15px}
.btn.ghost{background:#fff;color:var(--c)}.btn.line{background:transparent;border:1px solid rgba(255,255,255,.5)}
.hero{position:relative;min-height:760px;display:flex;align-items:center;color:#fff;background:#0b1220 center/cover no-repeat}
.hero:before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(6,12,28,.9),rgba(6,12,28,.55))}
.hero .wrap{position:relative;display:grid;grid-template-columns:1.1fr .9fr;gap:48px;align-items:center;padding-top:110px;padding-bottom:70px}
.eyebrow{color:var(--c);font-weight:800;letter-spacing:.2em;font-size:13px;text-transform:uppercase}
h1{font-family:'Archivo Black',sans-serif;font-size:clamp(36px,5vw,58px);line-height:1.02;margin:14px 0 18px;text-transform:uppercase}h1 span{color:var(--c)}
.lead{font-size:19px;line-height:1.6;color:#e2e8f0;max-width:560px}.phone{font-size:26px;font-weight:800;color:#fff;text-decoration:none;display:inline-flex;align-items:center;gap:10px;margin:22px 0}.pi{color:var(--c);display:inline-flex}.phone .pi svg{width:24px;height:24px}
.badge{display:inline-flex;gap:8px;align-items:center;border:1px solid rgba(255,255,255,.25);border-radius:999px;padding:9px 16px;font-weight:600;background:rgba(255,255,255,.06)}
.badge b{color:#fbbf24}
.quote{background:#0b1220;border:1px solid rgba(255,255,255,.12);border-radius:10px;padding:30px}
.quote h3{font-family:'Archivo Black',sans-serif;text-align:center;font-size:30px;margin:0 0 6px;text-transform:uppercase}.quote p{text-align:center;color:#cbd5e1;margin:0 0 20px}
.quote label{display:block;font-weight:700;font-size:14px;margin:12px 0 6px}.quote input,.quote textarea{width:100%;padding:12px;border-radius:4px;border:0;font:inherit}.quote textarea{min-height:90px}
.quote .btn{width:100%;justify-content:center;margin-top:16px;text-transform:uppercase;letter-spacing:.06em}.quote .note{font-size:12px;color:#94a3b8;margin-top:10px;text-align:center}
section{padding:90px 0;scroll-margin-top:70px}.k{color:var(--c);font-weight:700;letter-spacing:.24em;font-size:12px;text-transform:uppercase;font-family:ui-monospace,Menlo,monospace}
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
.allsvc{display:flex;justify-content:space-between;align-items:center;margin-top:14px;padding:22px 26px;border-radius:6px;background:var(--c);color:#fff;text-decoration:none;font-size:20px;font-weight:700}
.allsvc span{transition:transform .2s}.allsvc:hover span{transform:translateX(6px)}
.how{background:var(--dark);color:#fff;text-align:center}.how h2{font-family:Manrope,sans-serif;font-weight:800}
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:24px;margin-top:44px;position:relative}
.steps:before{content:"";position:absolute;top:24px;left:12%;right:12%;height:1px;background:rgba(255,255,255,.15)}
.step{position:relative}.step .ic{width:48px;height:48px;border-radius:50%;background:var(--c);display:grid;place-items:center;margin:0 auto 16px;position:relative}
.step .n{font:600 11px ui-monospace,Menlo,monospace;letter-spacing:.24em;color:#94a3b8}.step h3{font-family:Manrope,sans-serif;font-weight:800;font-size:19px;margin:6px 0 8px}
.step p{color:#94a3b8;font-size:14px;line-height:1.6;margin:0 auto;max-width:230px}
.how .more{display:inline-block;margin-top:40px;color:var(--c);font-weight:600}
.faqa{background:#e6edf8}.faqa .wrap{display:grid;grid-template-columns:1fr 1.05fr;gap:50px;align-items:start}
.faqa h2{font-family:Manrope,sans-serif;font-weight:800;font-size:clamp(32px,4vw,46px);letter-spacing:-.02em}.faqa h2 mark{background:var(--c);color:#fff;padding:0 8px}
details{border-bottom:1px solid #cbd5e1;padding:14px 0}summary{cursor:pointer;list-style:none;display:flex;justify-content:space-between;font-weight:500;font-size:16px}
summary::-webkit-details-marker{display:none}summary:after{content:"⌄";font-size:18px;transition:transform .2s}details[open] summary:after{transform:rotate(180deg)}
details p{color:#475569;line-height:1.65;margin:10px 0 0}.still{margin-top:22px;color:#334155}.still a{color:var(--c);font-weight:600}
.map{width:100%;height:440px;border:0;border-radius:14px}.chipsa{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.chipsa span{display:inline-flex;gap:6px;align-items:center;background:#dbe4f3;border:1px solid #c7d3e8;border-radius:4px;padding:8px 12px;font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#1e293b}
.work{background:#fff}.gal{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:26px}.gal img{width:100%;height:220px;object-fit:cover;border-radius:8px;display:block}
.gal img:first-child{grid-column:span 2;grid-row:span 2;height:450px}
.reviews{position:relative;background:#0b1220 center/cover;color:#fff}.reviews:before{content:"";position:absolute;inset:0;background:rgba(6,12,28,.82)}
.reviews .wrap{position:relative}.rhead{display:flex;justify-content:space-between;align-items:start;gap:20px;flex-wrap:wrap}
.reviews h2{font-family:Manrope,sans-serif;font-weight:800;font-size:clamp(34px,4.5vw,52px);letter-spacing:-.02em;margin:6px 0 10px}
.mention{display:flex;flex-wrap:wrap;align-items:center;gap:8px;font-size:12px;font-weight:700;letter-spacing:.04em;color:#cbd5e1;text-transform:uppercase}
.mention span{border:1px solid rgba(255,255,255,.3);border-radius:999px;padding:5px 12px;text-transform:none;font-weight:500;color:#fff;font-size:13px;letter-spacing:0}
.track{position:relative;margin-top:22px}.rv{display:flex;gap:16px;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;padding-bottom:4px}.rv::-webkit-scrollbar{display:none}
.r{flex:0 0 272px;scroll-snap-align:start;background:#111318;border:1px solid rgba(255,255,255,.1);border-radius:12px;padding:18px 16px 16px;display:flex;flex-direction:column}
.r .top{display:flex;justify-content:space-between;align-items:center}.r .s{color:#f5b301;letter-spacing:1px}
.r p{line-height:1.6;color:#d1d5db;margin:12px 0 0;font-size:14px;display:-webkit-box;-webkit-line-clamp:5;-webkit-box-orient:vertical;overflow:hidden}
.r.open p{-webkit-line-clamp:unset}.r .full{background:none;border:0;color:var(--c);font-size:12px;padding:0;margin:14px 0 18px;cursor:pointer;text-align:left}
.r .who{display:flex;gap:10px;align-items:center;border-top:1px solid rgba(255,255,255,.1);padding-top:14px;margin-top:auto;font-weight:700;font-size:13px}
.r .av{width:30px;height:30px;border-radius:50%;background:#0b1220;border:1px solid rgba(255,255,255,.2);display:grid;place-items:center;font-size:11px;overflow:hidden}.r .av img{width:100%;height:100%;object-fit:cover}
.r small{color:#94a3b8;font-weight:400;display:block;font-size:11px}
.arrow.prev{left:-6px;right:auto}.arrow.off{opacity:0;pointer-events:none}.arrow{transition:opacity .2s;position:absolute;right:-6px;top:50%;transform:translateY(-50%);width:38px;height:38px;border-radius:50%;background:#111318;border:1px solid rgba(255,255,255,.2);color:#fff;cursor:pointer;font-size:18px}
.leave{max-width:360px;margin:44px auto 0;background:#111318;border:1px solid rgba(255,255,255,.12);border-radius:12px;padding:22px;text-align:center}
.leave h3{font-family:Manrope,sans-serif;font-weight:800;font-size:21px;margin:0}.leave .s{color:#f5b301;font-size:20px;letter-spacing:2px;margin:6px 0 14px}
.leave .btn{border-radius:999px;padding:11px 26px;font-size:13px;font-weight:600;letter-spacing:.04em}
.cta{background:var(--c);color:#fff;text-align:center;padding:64px 0 70px}.cta .k{color:#dbeafe;letter-spacing:.2em}
.cta h2{color:#fff;font-family:Manrope,sans-serif;font-weight:800;font-size:clamp(36px,5vw,60px);letter-spacing:-.02em;margin:12px 0 22px}
.cta .row{display:flex;gap:22px;justify-content:center;align-items:center;flex-wrap:wrap}.cta .btn{background:#fff;color:#1e3a8a;font-weight:600;padding:14px 32px;border-radius:4px}
.cta .tel{display:inline-flex;gap:8px;align-items:center;color:#fff;text-decoration:none;font-weight:800;font-size:20px}
footer{background:var(--dark);color:#94a3b8;padding:46px 0 26px;font-size:14px}
.fgrid{display:grid;grid-template-columns:200px 1fr 1fr;gap:30px 40px}.fcard{background:#0e1117;border-radius:8px;padding:22px 18px;text-align:center;grid-row:span 2;align-self:start}
.fcard h4{color:#fff;font-family:Manrope,sans-serif;font-weight:800;font-size:17px;margin:0 0 10px;text-transform:uppercase}.fcard .s{color:#f5b301;font-size:13px}.fcard .s b{color:#fff;margin-left:4px}
.fcard a.t,.fcard div.t{display:flex;gap:6px;justify-content:center;align-items:center;text-decoration:none;margin-top:12px;color:#cbd5e1}
.fcard .bt{display:flex;gap:6px;margin-top:18px}.fcard .bt a{flex:1;padding:10px 4px;font-size:12px;font-weight:700;text-decoration:none;color:#fff;border:1px solid rgba(255,255,255,.4)}.fcard .bt a+a{background:var(--c);border-color:var(--c);color:#0b1220}
.fcol h5{color:#fff;font-size:13px;letter-spacing:.06em;margin:0 0 10px;padding-bottom:10px;border-bottom:1px solid rgba(255,255,255,.1);text-transform:uppercase}
.fcol a,.fcol div{display:block;color:#94a3b8;text-decoration:none;padding:5px 0}.fcol a.more{color:var(--c)}.fcol .hr{display:flex;justify-content:space-between}
.fbot{display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap;border-top:1px solid rgba(255,255,255,.1);margin-top:30px;padding-top:20px;font-size:12px}.fbot nav{display:flex;gap:18px}.fbot a{text-decoration:none}
.credit{font-size:11px;color:#64748b;margin-top:12px}
.callpill{position:fixed;left:18px;bottom:18px;z-index:60;display:inline-flex;gap:8px;align-items:center;background:var(--c);color:#fff;text-decoration:none;font-weight:700;padding:12px 18px;border-radius:999px;box-shadow:0 10px 30px rgba(0,0,0,.35);opacity:0;transform:translateY(20px);pointer-events:none;transition:.25s}
.callpill.on{opacity:1;transform:none;pointer-events:auto}
.chat{position:fixed;right:22px;bottom:22px;z-index:60;width:60px;height:60px;border-radius:50%;background:var(--c);display:grid;place-items:center;box-shadow:0 10px 30px rgba(0,0,0,.3)}
.chat{border:0;cursor:pointer}
.cw{position:fixed;right:22px;bottom:94px;z-index:61;width:330px;max-width:calc(100vw - 30px);background:#fff;border-radius:14px;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,.35);opacity:0;transform:translateY(16px) scale(.98);pointer-events:none;transition:.2s;color:#0b1220}
.cw.on{opacity:1;transform:none;pointer-events:auto}
.cwh{background:var(--c);color:#fff;display:flex;gap:10px;align-items:center;padding:12px 14px}.cwh b{display:block;font-size:14px}.cwh small{font-size:11px;opacity:.9}.cwh small i{display:inline-block;width:7px;height:7px;border-radius:50%;background:#22c55e;margin-right:5px}
.cwh button{margin-left:auto;width:26px;height:26px;border-radius:50%;border:0;background:rgba(255,255,255,.2);color:#fff;cursor:pointer;font-size:16px}
.cwi{width:34px;height:34px;border-radius:50%;background:rgba(255,255,255,.2);display:grid;place-items:center;flex:0 0 auto}.cwi.sm{width:22px;height:22px;background:#e0e7ff;color:var(--c);align-self:end}
.cwb{padding:14px 16px 16px}.msg{display:flex;gap:6px;margin-bottom:12px}.msg p{margin:0;background:#e8eefb;border-radius:14px 14px 14px 4px;padding:12px;font-size:13px;line-height:1.5}
.cw label{display:block;font-size:12px;font-weight:600;margin:12px 0 6px;color:#334155}.cw input,.cw textarea{width:100%;border:1px solid #d6dbe4;border-radius:6px;padding:10px;font:inherit;font-size:13px}.cw textarea{min-height:68px}
.cw .btn{width:100%;justify-content:center;margin-top:12px;font-size:14px}.cwn{font-size:11px;color:#64748b;margin-top:8px;text-align:center}
@media (max-width:1160px){.links{display:none}}@media (max-width:1000px){.hero .wrap,.about .wrap,.faqa .wrap{grid-template-columns:1fr}.grid{grid-template-columns:1fr 1fr}.collage{height:400px}.collage .a{height:340px}.steps{grid-template-columns:1fr 1fr}.steps:before{display:none}.fgrid{grid-template-columns:1fr 1fr}.fcard{grid-row:auto}.gal{grid-template-columns:1fr 1fr}}
@media (max-width:560px){.grid,.fgrid{grid-template-columns:1fr}.nav .btn.ghost{display:none}.steps{grid-template-columns:1fr}}
</style></head><body>
<div class="demo-bar">Website preview built for ${esc(name)} by Service Flow Systems</div>
<header id="top"><div class="nav"><a class="brand" href="#">${esc(name)}<small>${esc(trade.trade)}</small></a>
<nav class="links"><a href="#">Home</a>${work.length ? `<a href="#work">Our Work</a>` : ""}<a href="#services">Services</a><a href="#about">About</a><a href="#areas">Service Areas</a>${reviews.length ? `<a href="#reviews">Reviews</a>` : ""}<a href="#contact">Contact</a></nav>
<div style="display:flex;gap:10px">${phone ? `<a class="btn ghost" href="tel:${esc(tel)}">${ph}</a>` : ""}<a class="btn" href="#quote">Get Free Quote</a></div></div></header>

<div class="hero" style="background-image:url('${esc(img(0))}')"><div class="wrap">
<div><div class="eyebrow">${esc(name)}</div><h1>${esc(trade.trade)}<br><span>${esc(where || "Near You")}</span></h1>
<p class="lead">${esc(trade.trade)} for ${esc(city || "your area")} and nearby towns. Free estimates, honest prices, and a team that picks up the phone.</p>
${phone ? `<a class="phone" href="tel:${esc(tel)}">${ph}</a><br>` : ""}
${rating ? `<span class="badge"><b>★ ${esc(rating)}</b> from ${count} Google review${count === 1 ? "" : "s"}</span>` : ""}</div>
<form class="quote" id="quote" onsubmit="event.preventDefault();this.querySelector('.note').textContent='This is a preview. On your live site, this goes straight to your phone.';">
<h3>Get A Quote</h3><p>Free estimate. Fast reply.</p>
<label>Full Name *</label><input placeholder="John Smith"><label>Phone Number</label><input placeholder="(555) 555-0123">
<label>What do you need? *</label><textarea placeholder="Tell us about the job and your address."></textarea>
<button class="btn" type="submit">Get A Quote</button><div class="note">Replies go straight to the owner's phone.</div></form>
</div></div>

<section class="about" id="about" style="background-image:url('${esc(img(1))}')"><div class="wrap">
<div class="collage">${img(1) ? `<img class="a" src="${esc(img(1))}" alt="${esc(name)}">` : ""}${img(2) ? `<img class="b" src="${esc(img(2))}" alt="">` : ""}${img(3) ? `<img class="c" src="${esc(img(3))}" alt="">` : ""}</div>
<div><div class="k">[ Serving ${esc(city || "local")} customers ]</div><h2>The ${esc(t1)} team ${esc(city || "locals")} <mark>trusts</mark></h2>
<blockquote>${esc(about)}</blockquote>
<p>Every job gets a clear price up front, clean work, and someone who explains your options. That's why customers come back and send their friends.</p>
${count ? `<div class="stat"><b>${count}+</b>GOOGLE REVIEWS${rating ? ` · ${esc(rating)} STARS` : ""}</div>` : ""}
<a class="btn" href="#quote" style="margin-top:18px">Get A Free Quote &rarr;</a></div></div></section>

<section class="svc" id="services"><div class="wrap"><div class="svc-head"><div><div class="k">[ What we do ]</div><h2>${esc(trade.trade)}<br>services</h2></div><p>The jobs ${esc(city || "local")} customers call us for most.</p></div>
<div class="grid">${trade.services.map((s, i) => `<a class="card" href="#quote">${img(i + 4) ? `<img src="${esc(img(i + 4))}" alt="${esc(s)}" loading="lazy">` : ""}<div>${esc(s)}<span>&rarr;</span></div></a>`).join("")}</div>
<a class="allsvc" href="#quote">All services <span>&rarr;</span></a></div></section>

<section class="how" id="how"><div class="wrap"><div class="k">[ How it works ]</div><h2>From your call to a job done right</h2>
<div class="steps">${steps.map((s, i) => `<div class="step"><div class="ic">${svg(s[2])}</div><div class="n">STEP 0${i + 1}</div><h3>${s[0]}</h3><p>${s[1]}</p></div>`).join("")}</div>
<a class="more" href="#quote">Get your free quote</a></div></section>

<section class="faqa" id="areas"><div class="wrap">
<div><div class="k">[ FAQ ]</div><h2>Answers<br>before you <mark>call</mark></h2>
${faqs.map((f) => `<details><summary>${esc(f[0])}</summary><p>${esc(f[1])}</p></details>`).join("")}
<p class="still">Still have questions? <a href="${phone ? "tel:" + esc(tel) : "#quote"}">Contact us</a></p></div>
<div><div class="k">[ Service areas ]</div><h2>Proudly serving ${esc(city || "your area")} and surrounding areas</h2>
${p.location ? `<iframe class="map" loading="lazy" src="https://maps.google.com/maps?q=${encodeURIComponent(city && state ? city + ", " + state : p.location.latitude + "," + p.location.longitude)}&z=10&output=embed" title="Service area map"></iframe>` : ""}
<div class="chipsa">${towns.map((t) => `<span>&#9906; ${esc(t)}</span>`).join("")}</div></div></div></section>

${work.length ? `<section class="work" id="work"><div class="wrap"><div class="k">[ Our work ]</div><h2>Recent jobs</h2>
<div class="gal">${work.map((w) => `<img src="${esc(w.url)}" alt="${esc(name)} job" loading="lazy">`).join("")}</div></div></section>` : ""}

${reviews.length ? `<section class="reviews" id="reviews" style="background-image:url('${esc(img(0))}')"><div class="wrap">
<div class="rhead"><div><div class="k">[ Reviews ]</div><h2>What customers say</h2>
${chips.length ? `<div class="mention">Customers consistently mention ${chips.map((c) => `<span>&#10003; ${esc(c)}</span>`).join("")}</div>` : ""}</div>
<a class="btn line" href="#quote">CONTACT US NOW &rarr;</a></div>
<div class="track"><div class="rv" id="rv">${reviews.map((r) => { const n = r.authorAttribution?.displayName || "Google user"; return `<div class="r"><div class="top"><span class="s">${stars(r.rating)}</span><b style="color:#cbd5e1">G</b></div>
<p>${esc(rtext(r))}</p><button class="full" onclick="this.parentNode.classList.toggle('open');this.textContent=this.parentNode.classList.contains('open')?'Show less':'Read full'">Read full</button>
<div class="who"><span class="av">${r.authorAttribution?.photoUri ? `<img src="${esc(r.authorAttribution.photoUri)}" alt="">` : esc(n[0])}</span><div>${esc(n)}<small>Review from Google</small></div></div></div>`; }).join("")}</div>
<button class="arrow prev" id="rvp" aria-label="Previous" onclick="document.getElementById('rv').scrollBy({left:-290,behavior:'smooth'})">&lsaquo;</button><button class="arrow" id="rvn" aria-label="Next" onclick="document.getElementById('rv').scrollBy({left:290,behavior:'smooth'})">&rsaquo;</button></div>
<div class="leave"><h3>Review us on Google</h3><div class="s">★★★★★</div><a class="btn" href="${esc(review)}" target="_blank" rel="noopener">LEAVE US A REVIEW</a></div>
</div></section>` : ""}

<div class="cta" id="contact"><div class="wrap"><div class="k">PROJECT: YOURS · STATUS: READY TO START</div><h2>${esc(name)}</h2>
<div class="row"><a class="btn" href="#quote">GET FREE QUOTE</a>${phone ? `<a class="tel" href="tel:${esc(tel)}">${phoneIcon} ${esc(phone)}</a>` : ""}</div></div></div>

<footer><div class="wrap"><div class="fgrid">
<div class="fcard"><h4>${esc(name)}</h4>${rating ? `<div class="s">★★★★★<b>${esc(rating)}</b> <span style="color:#94a3b8">(${count})</span></div>` : ""}
${phone ? `<a class="t" href="tel:${esc(tel)}">${phoneIcon} ${esc(phone)}</a>` : ""}${where ? `<div class="t">${esc(where)}</div>` : ""}
<div class="bt"><a href="${phone ? "tel:" + esc(tel) : "#quote"}">CONTACT</a><a href="#quote">GET A QUOTE</a></div></div>
<div class="fcol"><h5>Services</h5>${trade.services.map((s) => `<a href="#services">${esc(s)}</a>`).join("")}<a class="more" href="#services">All services &rarr;</a></div>
<div class="fcol"><h5>Service Areas</h5>${towns.map((t) => `<a href="#areas">${esc(t)}</a>`).join("")}<a class="more" href="#areas">All areas &rarr;</a></div>
<div class="fcol"><h5>Business</h5><a href="#">Home</a><a href="#about">About</a>${work.length ? `<a href="#work">Our Work</a>` : ""}${reviews.length ? `<a href="#reviews">Reviews</a>` : ""}<a href="#how">What to Expect</a><a href="#contact">Contact</a></div>
${hours.length ? `<div class="fcol"><h5>Hours</h5>${hours.map((h) => `<div class="hr"><span>${esc(h[0])}</span><span>${esc(h[1])}</span></div>`).join("")}</div>` : ""}
</div>
<div class="fbot"><div>&copy; ${year} ${esc(name)}. All rights reserved.</div><nav><a href="#">Privacy</a><a href="#">Terms</a><a href="#">Sitemap</a></nav></div>
<div class="credit">${credits ? "Photos: " + esc(credits) + " via Google · " : ""}Preview by Service Flow Systems</div></div></footer>
${phone ? `<a class="callpill" id="callpill" href="tel:${esc(tel)}">${phoneIcon} ${esc(phone)}</a>` : ""}
<div class="cw" id="cw"><div class="cwh"><span class="cwi">${svg('<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>', 18)}</span><div><b>${esc(name)}</b><small><i></i>Replies on his personal phone</small></div><button aria-label="Close" onclick="document.getElementById('cw').classList.remove('on')">&times;</button></div>
<div class="cwb"><div class="msg"><span class="cwi sm">${svg('<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>', 12)}</span><p>This text goes straight to my personal phone. I will make sure to get back to you the second I'm free!</p></div>
<form onsubmit="event.preventDefault();this.querySelector('.cwn').textContent='This is a preview. On your live site, this texts the owner straight away.'">
<label>Your Name *</label><input placeholder="John Smith"><label>Phone Number *</label><input placeholder="(404) 555-0000"><label>Message</label><textarea placeholder="What can I help you with?"></textarea>
<button class="btn" type="submit">${svg('<path d="m22 2-7 20-4-9-9-4z"/><path d="M22 2 11 13"/>', 16)} Send Message</button><div class="cwn"></div></form></div></div>
<button class="chat" aria-label="Chat" onclick="document.getElementById('cw').classList.toggle('on')"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg></button>
<script>(function(){var h=document.getElementById('top'),c=document.getElementById('callpill');function f(){var y=window.scrollY>80;h.classList.toggle('stuck',y);if(c)c.classList.toggle('on',window.scrollY>400)}window.addEventListener('scroll',f,{passive:true});f();var r=document.getElementById('rv'),a=document.getElementById('rvp'),b=document.getElementById('rvn');if(r&&a&&b){var g=function(){a.classList.toggle('off',r.scrollLeft<8);b.classList.toggle('off',r.scrollLeft+r.clientWidth>=r.scrollWidth-8)};r.addEventListener('scroll',g,{passive:true});window.addEventListener('resize',g);g()}})();</script>
</body></html>`;
}

export default async (req) => {
  const key = process.env.GOOGLE_PLACES_KEY, pass = process.env.DEMO_PASSCODE;
  if (!key || !pass) return json({ error: "Not set up yet: add GOOGLE_PLACES_KEY and DEMO_PASSCODE in Netlify." }, 500);
  if (req.headers.get("x-demo-key") !== pass) return json({ error: "Wrong passcode." }, 401);
  const store = getStore({ name: "demos", consistency: "strong" });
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
    const towns = await nearbyTowns(p, key, comp(p, "locality") || comp(p, "postal_town"));
    await store.set(slug, render(p, photos, { color: body.color, towns }));
    const entry = { slug, placeId: p.id, name, address: p.formattedAddress || "", built: new Date().toISOString(), seconds: +((Date.now() - t0) / 1000).toFixed(1), color: body.color || "auto" };
    await store.setJSON("_index", [entry, ...index.filter((d) => d.slug !== slug)].slice(0, 500));
    return json({ ok: true, ...entry, url: `${url.origin}/demo/${slug}`, photos: photos.length, reviews: Math.min(5, (p.reviews || []).length) });
  } catch (e) {
    return json({ error: e.message || String(e) }, 400);
  }
};

export const config = { path: "/api/demo-build" };
