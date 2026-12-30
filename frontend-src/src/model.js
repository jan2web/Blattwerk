// Everything the page works out itself. No DOM in here.

const plain = (text) => text.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/ß/g, 'ss').toLowerCase();

/** Finds plants by German, English, botanical and other names. Names that start with the text come first. */
export function searchSpecies(species, query, lang) {
  const q = plain(query.trim());
  const sorted = [...species].sort((a, b) => a[lang].localeCompare(b[lang], lang));
  if (!q) return sorted;
  const rank = (entry) => {
    const names = [entry[lang], entry.de, entry.en, entry.bot, ...(entry.alt || [])].map(plain);
    if (names[0].startsWith(q)) return 0;
    if (names.some((name) => name.split(/[\s-]+/).some((word) => word.startsWith(q)) || name.startsWith(q))) return 1;
    return names.some((name) => name.includes(q)) ? 2 : 3;
  };
  const hits = sorted.map((entry) => [rank(entry), entry]).filter(([r]) => r < 3).sort((a, b) => a[0] - b[0]).map(([, entry]) => entry);
  // "Gluecksfeder" typed without umlauts.
  const short = q.replace(/([aou])e/g, '$1');
  return hits.length || short === q ? hits : searchSpecies(species, short, lang);
}

/** Groups plants by room. Plants without a room come last. */
export function byRoom(plants, areas, noRoom, lang) {
  const rooms = new Map();
  for (const plant of plants) {
    const name = areas?.[plant.area_id]?.name ?? null;
    if (!rooms.has(name)) rooms.set(name, []);
    rooms.get(name).push(plant);
  }
  return [...rooms]
    .sort(([a], [b]) => (a === null) - (b === null) || (a ?? '').localeCompare(b ?? '', lang))
    .map(([name, list]) => ({ name: name ?? noRoom, plants: list.sort((a, b) => a.name.localeCompare(b.name, lang)) }));
}

export const count = (plants, state) => plants.filter((plant) => plant.state === state).length;

/** "Monstera", then "Monstera 2" and so on. */
export function uniqueName(name, plants) {
  const taken = new Set(plants.map((plant) => plant.name.toLowerCase()));
  let result = name;
  for (let n = 2; taken.has(result.toLowerCase()); n++) result = `${name} ${n}`;
  return result;
}

/** How many days the calendar really takes in the room as it is now. */
export const daysHere = (plant) => Math.max(1, Math.round((plant.interval * 100) / plant.room.demand));

/** The spots that make sense with this heating. The chosen one always stays in the list. */
export function spotsFor(heating, chosen = null) {
  const hidden = { radiators: ['floor_heated'], floor: ['floor', 'sill_radiator'], other: ['floor_heated', 'sill_radiator'] }[heating] ?? [];
  return ['floor_heated', 'floor', 'sill_radiator', 'sill', 'raised'].filter((spot) => spot === chosen || !hidden.includes(spot));
}

/** "18 °C", in the unit of Home Assistant. The catalogue and the server speak Celsius. */
export const degrees = (celsius, unit = '°C') => `${Math.round(unit === '°F' ? celsius * 1.8 + 32 : celsius)} ${unit}`.replace('-', '−');

/** Whole days from today to an ISO date. */
export function daysUntil(iso, today = new Date()) {
  const [y, m, d] = iso.split('-').map(Number);
  return Math.round((Date.UTC(y, m - 1, d) - Date.UTC(today.getFullYear(), today.getMonth(), today.getDate())) / 864e5);
}

/** The last two weeks as pieces of a line. A piece ends where the sensor was silent for half a day. */
export function chartPieces(history, now, days = 14, gap = 43200) {
  const pieces = [];
  let last = null;
  for (const point of history) {
    if (point[0] < now - days * 86400) continue;
    if (last === null || point[0] - last > gap) pieces.push([]);
    pieces.at(-1).push(point);
    last = point[0];
  }
  return pieces;
}
