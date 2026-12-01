"use strict";

const byId = (id) => document.getElementById(id);
let latest = null;
let map = null;
let layer = null;

/** Create an element with safe text content. */
function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

function renderTables(data) {
  const teams = new Map(data.assignments.map((a) => [a.rank, a]));
  byId("plan").replaceChildren(...data.zones.map((z) => {
    const a = teams.get(z.rank);
    const facility = z.facility_m === null ? z.facility : `${z.facility} (${z.facility_m} m)`;
    const row = document.createElement("tr");
    [z.rank, z.severity, z.score, `${z.lat.toFixed(5)}, ${z.lon.toFixed(5)}`,
      a.team, a.decision, a.supplies.join(", "), z.reason, facility]
      .forEach((value) => row.append(element("td", value)));
    return row;
  }));
  byId("records").replaceChildren(...data.detections.map((d) => {
    const row = document.createElement("tr");
    [d.class, d.time_s, `${d.x1}, ${d.y1}, ${d.x2}, ${d.y2}`, d.lat, d.lon, d.conf]
      .forEach((value) => row.append(element("td", value)));
    return row;
  }));
  const blocked = data.roads.filter((r) => r.blocked);
  byId("blocked").replaceChildren(...blocked.map((r) =>
    element("li", `From ${r.lat1}, ${r.lon1} to ${r.lat2}, ${r.lon2}`)));
  byId("log").replaceChildren(...data.log.map((l) => element("li", `${l.agent}: ${l.message}`)));
}

function renderMap(data) {
  if (!window.L) return;
  if (!map) {
    map = L.map("map");
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",
      { maxZoom: 19, attribution: "&copy; OpenStreetMap contributors" }).addTo(map);
    layer = L.featureGroup().addTo(map);
  }
  layer.clearLayers();
  data.roads.forEach((r) => L.polyline([[r.lat1, r.lon1], [r.lat2, r.lon2]],
    r.blocked ? { color: "#b00020", dashArray: "6 8", weight: 5 }
      : { color: "#555", weight: 3 }).addTo(layer));
  data.assignments.filter((a) => a.route.length)
    .forEach((a) => L.polyline(a.route, { color: "#0b4f8a", weight: 3 }).addTo(layer));
  data.zones.forEach((z) => {
    const icon = L.divIcon({ className: "zone-label", html: String(Number(z.rank)), iconSize: [26, 26] });
    L.marker([z.lat, z.lon], { icon, title: `Priority ${z.rank}, ${z.severity} severity` })
      .bindPopup(element("span", z.reason)).addTo(layer);
  });
  map.fitBounds(layer.getBounds().pad(0.2));
}

async function analyse(url, options) {
  byId("status").textContent = "Analysing…";
  try {
    const response = await fetch(url, options);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    latest = data;
    renderTables(data);
    renderMap(data);
    byId("csv").disabled = byId("geojson").disabled = false;
    byId("status").textContent = `Done: ${data.zones.length} priority zones.`;
  } catch (error) {
    byId("status").textContent = `Error: ${error.message}`;
  }
}

function download(name, content, type) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([content], { type }));
  link.download = name;
  link.click();
  URL.revokeObjectURL(link.href);
}

byId("sample").addEventListener("click", () => analyse("/api/sample"));
byId("upload").addEventListener("submit", (event) => {
  event.preventDefault();
  analyse("/api/analyze", { method: "POST", body: new FormData(event.target) });
});
byId("csv").addEventListener("click", () =>
  download("detections.csv", latest.exports.csv, "text/csv"));
byId("geojson").addEventListener("click", () =>
  download("detections.geojson", JSON.stringify(latest.exports.geojson), "application/geo+json"));
