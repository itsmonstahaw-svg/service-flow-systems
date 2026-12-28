// Booking notes copy for Service Flow Systems.
// When a call is booked in the SERVICE FLOW SYSTEMS sub-account, its "0. Call Booked" workflow
// sends a webhook here. We find the same lead by phone in COLD SMS and COLD SMS 2, and copy their
// notes (the scraper puts the Google reviews / GMB link in there) plus the "Google Maps Link"
// field into one note on the SFS contact, labelled with where it came from.
//
// Netlify env vars (never in code):
//   BOOKING_NOTES_SECRET   shared secret, sent by the workflow as ?k=<secret>
//   GHL_SFS_TOKEN          SERVICE FLOW SYSTEMS private integration token (contacts + notes write)
//   GHL_COLD1_TOKEN        COLD SMS token (contacts + notes read)
//   GHL_COLD2_TOKEN        COLD SMS 2 token (contacts + notes read)
//   GHL_COLD2_LOCATION     COLD SMS 2 location id
const API = "https://services.leadconnectorhq.com";
const SFS_LOCATION = "4eqi2rBevLPMIBdnk9B3";
const COLD1_LOCATION = "Y7c5c0rspiCyi0b1qaUc";
const MARKER = "Copied from cold accounts on booking";

const json = (obj, status = 200) => new Response(JSON.stringify(obj), {
  status, headers: { "content-type": "application/json", "cache-control": "no-store", "x-robots-tag": "noindex" },
});

async function ghl(token, path, init = {}) {
  const r = await fetch(API + path, {
    ...init,
    headers: { Authorization: "Bearer " + token, Version: "2021-07-28", Accept: "application/json", "Content-Type": "application/json", ...(init.headers || {}) },
  });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(`GHL ${r.status} on ${path.split("?")[0]}: ${(d && (d.message || d.msg)) || "error"}`);
  return d;
}

// US numbers come in many shapes; GHL stores E.164.
function e164(raw) {
  const d = String(raw || "").replace(/\D/g, "");
  if (d.length === 10) return "+1" + d;
  if (d.length === 11 && d.startsWith("1")) return "+" + d;
  return d ? "+" + d : "";
}

// Note bodies are HTML from the GHL editor: keep the text and turn links into their URLs.
function plain(html) {
  return String(html || "")
    .replace(/<a [^>]*href="([^"]+)"[^>]*>(.*?)<\/a>/gi, (_, href, text) => (text.replace(/<[^>]+>/g, "").trim() === href ? href : `${text.replace(/<[^>]+>/g, "").trim()} (${href})`))
    .replace(/<br\s*\/?>/gi, "\n").replace(/<\/p>/gi, "\n").replace(/<[^>]+>/g, "")
    .replace(/&nbsp;/g, " ").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&#39;/g, "'").replace(/&quot;/g, '"')
    .replace(/\n{3,}/g, "\n\n").trim();
}

async function findByPhone(token, location, phone) {
  const d = await ghl(token, `/contacts/search/duplicate?locationId=${location}&number=${encodeURIComponent(phone)}`);
  return d.contact || null;
}

async function mapsFieldId(token, location) {
  const d = await ghl(token, `/locations/${location}/customFields`);
  const f = (d.customFields || []).find((x) => /google maps link/i.test(x.name));
  return f ? f.id : null;
}

async function fromAccount(label, token, location, phone) {
  if (!token || !location) return { label, skipped: "no key set" };
  const c = await findByPhone(token, location, phone);
  if (!c) return { label, found: false };
  const full = (await ghl(token, `/contacts/${c.id}`)).contact || c;
  const notes = ((await ghl(token, `/contacts/${c.id}/notes`)).notes || [])
    .sort((a, b) => String(a.dateAdded).localeCompare(String(b.dateAdded)))
    .map((n) => ({ when: String(n.dateAdded || "").slice(0, 10), text: plain(n.body) }))
    .filter((n) => n.text);
  const fid = await mapsFieldId(token, location).catch(() => null);
  const maps = fid ? ((full.customFields || []).find((x) => x.id === fid) || {}).value || "" : "";
  return { label, found: true, business: full.companyName || "", tags: full.tags || [], maps, notes };
}

export default async (req) => {
  const url = new URL(req.url);
  const secret = process.env.BOOKING_NOTES_SECRET;
  if (!secret || url.searchParams.get("k") !== secret) return json({ ok: false, error: "unauthorized" }, 401);
  if (req.method !== "POST") return json({ ok: false, error: "POST only" }, 405);

  const sfsToken = process.env.GHL_SFS_TOKEN;
  if (!sfsToken) return json({ ok: false, error: "GHL_SFS_TOKEN not set" }, 500);

  const body = await req.json().catch(() => ({}));
  // GHL custom webhooks send standard contact fields at the top level (contact_id, phone) plus customData.
  const cd = body.customData || {};
  const phone = e164(cd.phone || body.phone || (body.contact && body.contact.phone));
  let sfsId = cd.contact_id || body.contact_id || (body.contact && body.contact.id) || "";
  if (!phone) return json({ ok: false, error: "no phone in webhook" }, 400);

  try {
    if (!sfsId) {
      const c = await findByPhone(sfsToken, SFS_LOCATION, phone);
      if (!c) return json({ ok: false, error: "SFS contact not found for " + phone }, 404);
      sfsId = c.id;
    }

    // Already copied for this contact (e.g. a reschedule): do nothing.
    const existing = (await ghl(sfsToken, `/contacts/${sfsId}/notes`)).notes || [];
    if (existing.some((n) => String(n.body || "").includes(MARKER))) return json({ ok: true, skipped: "already copied", contactId: sfsId });

    const results = await Promise.all([
      fromAccount("COLD SMS", process.env.GHL_COLD1_TOKEN, COLD1_LOCATION, phone).catch((e) => ({ label: "COLD SMS", error: e.message })),
      fromAccount("COLD SMS 2", process.env.GHL_COLD2_TOKEN, process.env.GHL_COLD2_LOCATION, phone).catch((e) => ({ label: "COLD SMS 2", error: e.message })),
    ]);

    const lines = [`${MARKER} (${new Date().toISOString().slice(0, 10)})`];
    const found = results.filter((r) => r.found);
    if (!found.length) lines.push("", "Not found in COLD SMS or COLD SMS 2 by phone " + phone + ".");
    for (const r of results) {
      if (r.error) { lines.push("", `${r.label}: lookup failed (${r.error})`); continue; }
      if (r.skipped) { lines.push("", `${r.label}: not checked (${r.skipped})`); continue; }
      if (!r.found) continue;
      lines.push("", `FROM ${r.label}${r.business ? " - " + r.business : ""}`);
      // WAVV dialer logs become one summary line; Google links go to the top as GMB.
      const isDial = (t) => /^\[ ?WAVV:/i.test(t);
      const dials = r.notes.filter((n) => isDial(n.text));
      const mine = r.notes.filter((n) => !isDial(n.text));
      const gmb = [r.maps, ...mine.map((n) => (n.text.match(/https?:\/\/(?:www\.)?(?:google\.[a-z.]+\/(?:maps|search)|maps\.app\.goo\.gl|goo\.gl\/maps|search\.google\.com\/local)\S*/i) || [])[0])]
        .filter(Boolean).filter((v, i, a) => a.indexOf(v) === i);
      for (const g of gmb) lines.push("GMB: " + g);
      if (dials.length) {
        const secs = dials.map((n) => +((n.text.match(/Duration:\s*(\d+)/i) || [])[1] || 0));
        const top = Math.max(...secs);
        lines.push(`Dialer: ${dials.length} call${dials.length > 1 ? "s" : ""}, last ${dials[dials.length - 1].when}, longest ${Math.floor(top / 60)}m ${top % 60}s`);
      }
      if (r.tags.length) lines.push("Tags: " + r.tags.join(", "));
      const notes = mine.filter((n) => !gmb.includes(n.text.trim()));
      lines.push(notes.length ? "Notes:" : "Notes: none");
      for (const n of notes) lines.push(`- ${n.when}: ${n.text}`);
    }

    await ghl(sfsToken, `/contacts/${sfsId}/notes`, { method: "POST", body: JSON.stringify({ body: lines.join("\n") }) });
    return json({ ok: true, contactId: sfsId, found: found.map((r) => r.label), notes: found.reduce((s, r) => s + r.notes.length, 0) });
  } catch (e) {
    return json({ ok: false, error: e.message }, 502);
  }
};

export const config = { path: "/api/booking-notes" };
