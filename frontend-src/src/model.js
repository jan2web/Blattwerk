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

/** "Monstera", then "Monstera 2" and so on. */
export function uniqueName(name, plants) {
  const taken = new Set(plants.map((plant) => plant.name.toLowerCase()));
  let result = name;
  for (let n = 2; taken.has(result.toLowerCase()); n++) result = `${name} ${n}`;
  return result;
}

/** How many days the calendar really takes in the room as it is now. */
export const daysHere = (plant) => Math.max(1, Math.round((plant.interval * 100) / plant.room.demand));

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

// --- The plan of a room: 8 x 8 places of half a metre. A window is [spot, direction]: twelve spots
// clockwise from the top left, three on every wall, and where the window faces in degrees.

const wallOf = (spot) => Math.floor(spot / 3);
const turned = (degrees) => ((degrees % 360) + 360) % 360;

/** Windows side by side are one: [{ spots, faces }]. */
export function joined(windows) {
  const found = [];
  for (const [spot, faces] of [...windows].sort((a, b) => a[0] - b[0])) {
    const last = found.at(-1);
    if (last && spot % 3 && last.spots.at(-1) === spot - 1 && last.faces === faces) last.spots.push(spot);
    else found.push({ spots: [spot], faces });
  }
  return found;
}

const neighbours = (spots, spot) => joined(spots.map((one) => [one, null])).find((group) => group.spots.includes(spot)).spots;

// While somebody draws a room. `top` is where the upper wall faces, it follows from the window `lead`.
// `own` are windows in slanted walls, which were changed on their own.
export const emptyLayout = { spots: [], top: null, lead: null, own: {} };

/** The windows of a layout. Their direction is null until one of them is known. */
export function windowsOf({ spots, top, own }) {
  return joined(spots.map((spot) => [spot, null])).flatMap((group) => {
    const changed = group.spots.find((spot) => spot in own);
    const faces = top === null ? null : changed === undefined ? turned(top + 90 * wallOf(group.spots[0])) : own[changed];
    return group.spots.map((spot) => [spot, faces]);
  });
}

/** The other way round: most windows agree where the upper wall faces, the others are slanted. */
export function layoutOf(windows) {
  const groups = joined(windows).map(({ spots, faces }) => ({ spots, faces, top: turned(faces - 90 * wallOf(spots[0])) }));
  const votes = (top) => groups.filter((group) => group.top === top).length;
  const lead = groups.reduce((best, group) => (best && votes(best.top) >= votes(group.top) ? best : group), null);
  const own = Object.fromEntries(groups.filter((group) => group.top !== lead.top).flatMap(({ spots, faces }) => spots.map((spot) => [spot, faces])));
  return { spots: windows.map(([spot]) => spot).sort((a, b) => a - b), top: lead?.top ?? null, lead: lead?.spots[0] ?? null, own };
}

export function toggleSpot(layout, spot) {
  if (!layout.spots.includes(spot)) return { ...layout, spots: [...layout.spots, spot].sort((a, b) => a - b) };
  const { [spot]: _, ...own } = layout.own;
  return { ...layout, own, spots: layout.spots.filter((other) => other !== spot) };
}

/** A direction for one window. The first one turns the whole room, any other only itself. */
export function turnWindow(layout, spot, faces) {
  const { spots, top, lead } = layout;
  const group = neighbours(spots, spot);
  const own = Object.fromEntries(Object.entries(layout.own).filter(([other]) => !group.includes(Number(other))));
  const implied = turned(faces - 90 * wallOf(spot));
  if (top === null || !spots.includes(lead) || group.includes(lead)) return { spots, top: implied, lead: spot, own };
  if (implied !== top) for (const other of group) own[other] = faces;
  return { spots, top, lead, own };
}

/** How far a place is from a window: [straight, sideways] in metres. */
export function away([spot], cell) {
  const x = (cell % 8) * 0.5 - 1.75;
  const y = Math.floor(cell / 8) * 0.5 - 1.75;
  const [straight, aside] = [[2 + y, x], [2 - x, y], [2 - y, -x], [2 + x, -y]][wallOf(spot)];
  return [straight, Math.abs(aside - ((spot % 3) - 1) * 1.25)];
}

/** The window a pot stands right in front of, or undefined. Beside it there is wall and no sill. */
export const windowAt = (windows, cell) => windows.find((window) => away(window, cell)[0] < 0.5 && away(window, cell)[1] < 0.65);

export const nearestWindow = (windows, cell) => [...windows].sort((a, b) => Math.hypot(...away(a, cell)) - Math.hypot(...away(b, cell)))[0];

export function moveCell(cell, key) {
  const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[key];
  if (!step) return cell;
  const within = (value) => Math.max(0, Math.min(7, value));
  return within(Math.floor(cell / 8) + step[1]) * 8 + within((cell % 8) + step[0]);
}

/** What the server calls a spot, from where the pot stands and how the room is heated. */
export function spotOf(stand, heating) {
  if (stand === 'sill') return heating === 'radiators' || heating === 'both' ? 'sill_radiator' : 'sill';
  if (stand === 'ground') return heating === 'floor' || heating === 'both' ? 'floor_heated' : 'floor';
  return 'raised';
}

export const standOf = (spot) => ({ sill: 'sill', sill_radiator: 'sill', floor: 'ground', floor_heated: 'ground' })[spot] ?? 'raised';

/** Only a place at a window has a sill. */
export const standsAt = (windows, cell) => (windowAt(windows, cell) ? ['sill', 'ground', 'raised'] : ['ground', 'raised']);

/** Where the upper edge of the phone points, in degrees from north, or null. `angle` is how far the screen is turned. */
export function headingOf({ webkitCompassHeading, absolute, alpha }, angle = 0) {
  if (Number.isFinite(webkitCompassHeading)) return turned(webkitCompassHeading + angle);
  return absolute && Number.isFinite(alpha) ? turned(360 - alpha + angle) : null;
}

/** A calmer value: a part of the way to the new one, over north if that is shorter. */
export const steadier = (before, now, part = 0.2) => (before === null ? now : turned(before + (turned(now - before + 180) - 180) * part));

// --- What is to do

/** The text of a care task: "feed", "final" for the last feed, or how a plant is cut. */
export const taskKind = (task) => (task.task === 'prune' ? task.how : task.final ? 'final' : task.task);

/** The same task of several plants is one line. */
export function careGroups(plants) {
  const groups = new Map();
  for (const plant of plants) {
    for (const task of plant.care) {
      const kind = taskKind(task);
      if (!groups.has(kind)) groups.set(kind, { kind, task: task.task, plants: [] });
      groups.get(kind).plants.push(plant);
    }
  }
  return [...groups.values()];
}

const WARNINGS = ['hot', 'cold', 'cool', 'damp', 'dry_air'];
export const warmthOf = (room) => room.soil_temperature ?? room.soil_guess ?? room.temperature;

/** What is wrong in the rooms, once for every room. The value is the one that is furthest off. */
export function warnings(plants, kinds = WARNINGS) {
  const found = new Map();
  for (const plant of plants) {
    for (const kind of plant.room.hints) {
      if (!kinds.includes(kind)) continue;
      // One pot can be cold in a warm room, so its soil gets a line of its own.
      const pot = kind !== 'damp' && kind !== 'dry_air' && warmthOf(plant.room) !== plant.room.temperature;
      const key = `${pot ? plant.id : plant.area_id} ${kind}`;
      const value = kind === 'damp' || kind === 'dry_air' ? plant.room.humidity : warmthOf(plant.room);
      const known = found.get(key);
      if (!known) found.set(key, { key, kind, pot, area_id: plant.area_id, value, plants: [plant] });
      else {
        known.plants.push(plant);
        known.value = kind === 'hot' ? Math.max(known.value, value) : Math.min(known.value, value);
      }
    }
  }
  return [...found.values()].sort((a, b) => WARNINGS.indexOf(a.kind) - WARNINGS.indexOf(b.kind));
}

const isoDay = (date) => `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
export const dayAfter = (days, today = new Date()) => isoDay(new Date(today.getFullYear(), today.getMonth(), today.getDate() + days));

/** What comes in the next days: watering and reminders, the nearest first. */
export function upcoming(plants, reminders, today = new Date()) {
  const water = plants.filter((plant) => plant.next && plant.state === 'good').map((plant) => ({ key: `n${plant.id}`, days: Math.max(1, daysUntil(plant.next, today)), plant }));
  const own = reminders
    .filter((reminder) => reminder.next && !reminder.due)
    .map((reminder) => ({ key: `r${reminder.id}`, days: daysUntil(isoDay(new Date(reminder.next)), today), plant: plants.find((plant) => plant.id === reminder.plant), reminder }))
    .filter((item) => item.plant);
  return [...water, ...own].sort((a, b) => a.days - b.days || (a.reminder?.time ?? '').localeCompare(b.reminder?.time ?? ''));
}

/** Guesses the sensor outdoors by its name. */
export const outdoorSensor = (sensors) => sensors.find((sensor) => /outdoor|outside|au(ß|ss)en|drau(ß|ss)en|wetter|weather|garten|garden|station|solar/i.test(`${sensor.name} ${sensor.entity_id}`));
