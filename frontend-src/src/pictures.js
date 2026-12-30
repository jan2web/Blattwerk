import { html } from 'lit';
import { unsafeSVG } from 'lit/directives/unsafe-svg.js';

// Hand-drawn plants in a pot of 80 x 88. The leaves stand on the edge of the pot at y 60.
const turn = (count, draw) => Array.from({ length: count }, (_, n) => draw(n)).join('');
const heart = (x, y, angle, size, color) =>
  `<g transform="translate(${x} ${y}) rotate(${angle}) scale(${size})" fill="${color}"><path d="M0 0C-9-6-15-17-10-27C-6-33 2-34 9-29C16-23 13-9 0 0Z"/><path d="M0-2C-1-12 0-20 1-28M-1-10-9-15M0-10 9-15M0-18-7-23M0-18 8-22" stroke="#0003" stroke-width="1.300" fill="none"/></g>`;
const blade = (x, y, angle, length, wide, color) => `<path transform="translate(${x} ${y}) rotate(${angle})" d="M0 0Q${-wide} ${-length * 0.6} 0 ${-length}Q${wide} ${-length * 0.6} 0 0Z" fill="${color}"/>`;
const oval = (x, y, angle, color, rx = 8, ry = 5.5) => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" transform="rotate(${angle} ${x} ${y})" fill="${color}"/>`;
const stems = (d, color, width = 2) => `<path d="${d}" stroke="${color}" stroke-width="${width}" fill="none" stroke-linecap="round"/>`;

const drawings = {
  leaves: stems('M40 60Q38 44 24 34M40 60Q42 40 40 24M40 60Q46 44 58 36M40 60Q36 52 20 50M40 60Q48 52 62 52', '#5c8f6b') + heart(25, 40, -38, 0.74, '#5f9c75') + heart(57, 41, 40, 0.74, '#69a87f') + heart(20, 54, -72, 0.6, '#4e8a65') + heart(62, 55, 72, 0.6, '#4e8a65') + heart(40, 34, 2, 0.94, '#7dbb91'),
  bush: stems('M40 60V34M40 60 28 40M40 60 53 40', '#6b9d5a') + [[28, 38], [53, 38], [40, 30], [34, 48], [47, 48], [23, 46], [58, 46], [33, 28], [48, 27], [40, 42]].map(([x, y], n) => oval(x, y, n % 2 ? 28 : -28, n % 3 ? '#7cb868' : '#93cc7c')).join(''),
  swords: [[31, -13, 38], [36, -5, 50], [42, 2, 56], [47, 8, 46], [52, 16, 34]].map(([x, angle, length], n) => blade(x, 62, angle, length, 6, '#d6c878') + blade(x, 62, angle, length - 4, 3.4, n % 2 ? '#5f8f6d' : '#4d7d5e')).join(''),
  lily: [[-62, 30, '#4e8a65'], [-34, 38, '#5f9c75'], [62, 30, '#4e8a65'], [34, 38, '#69a87f'], [0, 36, '#74b189']].map(([angle, length, color]) => blade(40, 60, angle, length, 9, color)).join('') + stems('M40 58Q37 34 33 20M40 58Q45 40 52 27', '#74b189', 1.8) + '<path d="M33 22Q22 14 31 2Q41 11 33 22Z" fill="#f6f3ea"/><path d="M52 29Q43 20 55 11Q62 22 52 29Z" fill="#e9e5d8"/>' + stems('M32.500 18l-.5-8M53 25l1-7', '#d9b968', 2.6),
  rosette: [[13, '#6f9d95', 9], [8, '#8fbab0', 7], [3.5, '#b5d6cc', 5]].map(([r, color, count], ring) => turn(count, (n) => `<path transform="translate(40 ${50 - ring * 2}) rotate(${(360 / count) * n + ring * 20})" d="M0 0Q-8 ${-r} 0 ${-r - 9}Q8 ${-r} 0 0Z" fill="${color}"/>`)).join(''),
  orchid: stems('M40 60Q34 34 44 18Q50 9 60 13', '#7c9a62') + '<path d="M40 60Q20 58 12 46Q30 44 40 60ZM40 60Q58 60 68 50Q52 44 40 60Z" fill="#4e8a65"/>' + [[38, 34], [43, 20], [56, 13]].map(([x, y], n) => `<g transform="translate(${x} ${y}) scale(${1 - 0.12 * n})">${turn(5, (k) => `<ellipse cy="-6" rx="4.600" ry="6.400" transform="rotate(${72 * k})" fill="${n % 2 ? '#e7bfe0' : '#f0d3ea'}"/>`)}<circle r="2.800" fill="#b45f93"/></g>`).join(''),
  cactus: '<rect x="29" y="14" width="22" height="50" rx="11" fill="#5f9c75"/><path d="M29 44h-6a6 6 0 0 1-6-6v-6a4 4 0 0 1 8 0v4h4zM51 38h5v-8a4 4 0 0 1 8 0v9a7 7 0 0 1-7 7h-6z" fill="#69a87f"/>' + stems('M35 20v38M40 17v42M45 20v38', '#ffffff33', 1.6) + turn(5, (n) => `<ellipse cx="40" cy="10" rx="2.600" ry="5" transform="rotate(${72 * n} 40 14)" fill="#f2948f"/>`) + '<circle cx="40" cy="14" r="2.400" fill="#f0cf8a"/>',
  palm: stems('M40 62Q41 48 40 34', '#a08463', 5) + [-104, -74, -42, -12, 18, 46, 76, 106].map((angle, n) => `<path transform="translate(40 34) rotate(${angle})" d="M0 0Q-7-16 2-31Q8-15 0 0Z" fill="${['#4e8a65', '#5f9c75', '#74b189'][n % 3]}"/>`).join(''),
  fern: [[-72, 32], [72, 32], [-50, 38], [50, 38], [-26, 42], [26, 42], [0, 44]].map(([angle, length], n) => `<g transform="translate(40 61) rotate(${angle})">${stems(`M0 0V${-length}`, '#4e8a65', 1.6)}${turn(Math.floor(length / 5), (k) => { const wide = 8 - k * 0.8; return oval(-wide / 2, -8 - k * 4.6, 24, n % 2 ? '#69a87f' : '#7dbb91', wide / 1.6, 2) + oval(wide / 2, -8 - k * 4.6, -24, n % 2 ? '#5f9c75' : '#74b189', wide / 1.6, 2); })}</g>`).join(''),
  // Hangs over the edge, so it is drawn in front of the pot.
  vine: heart(33, 56, -24, 0.7, '#5f9c75') + heart(48, 56, 22, 0.74, '#74b189') + heart(40, 52, 0, 0.8, '#7dbb91'),
  tree: stems('M40 62V36M40 46l-9-9M40 44l9-10', '#a08463', 3.4) + [[40, 20, 15], [26, 30, 11], [54, 29, 12], [40, 34, 11]].map(([x, y, r], n) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${['#69a87f', '#5f9c75', '#7dbb91', '#5f9c75'][n]}"/>`).join('') + [[34, 16], [46, 22], [27, 29], [54, 30], [40, 34], [42, 12]].map(([x, y], n) => oval(x, y, n % 2 ? 35 : -35, '#ffffff2e', 3.6, 1.8)).join(''),
};
const hanging = stems('M25 60Q17 66 18 80M55 60Q64 66 62 76M44 60Q47 66 45 72', '#5c8f6b', 1.8) + heart(18, 74, 200, 0.42, '#5f9c75') + heart(17, 84, 160, 0.42, '#7dbb91') + heart(63, 72, 165, 0.42, '#69a87f') + heart(61, 81, 195, 0.4, '#5f9c75') + heart(45, 76, 180, 0.4, '#74b189');

/** What an own plant can look like. */
export const pictures = Object.keys(drawings);

const looks = {
  cactus: 'astrophytum cactaceae cephalocereus cereus echinopsis euphorbia_ingens euphorbia_lactea euphorbia_obesa euphorbia_tirucalli euphorbia_trigona gymnocalycium kroenleinia lithops mammillaria opuntia orbea pachypodium parodia rebutia selenicereus_undatus',
  rosette: 'aechmea aeonium agave aloe_ ananas billbergia cotyledon crassula cryptanthus echeveria gasteria graptopetalum haworthiopsis kalanchoe_daig kalanchoe_tom neoregelia pachyphytum pinguicula sedum_rubro sempervivum dionaea drosera portulacaria streptocarpus_ion',
  swords: 'acorus allium aspidistra curcuma cymbopogon dracaena_ang dracaena_tri hippeastrum ledebouria ophiopogon sarracenia strelitzia tillandsia vriesea guzmania zingiber',
  lily: 'anthurium_and clivia spathiphyllum zantedeschia cyclamen',
  orchid: 'cattleya cymbidium dendrobium ludisia miltoniopsis oncidium paphiopedilum phalaenopsis vanda vuylstekeara',
  palm: 'beaucarnea caryota chamaedorea chamaerops cocos cordyline cycas cyperus dracaena dypsis howea livistona musa phoenix rhapis yucca zamia_',
  fern: 'adiantum anethum asparagus asplenium blechnum chlorophytum cyrtomium davallia microsorum mimosa nephrolepis pellaea phlebodium platycerium polyscias pteris selaginella',
  vine: 'aeschynanthus callisia ceropegia cissus columnea curio dischidia disocactus epiphyllum epipremnum episcia ficus_pumila hatiora hedera hoya jasminum muehlenbeckia nepenthes passiflora peperomia_prostrata philodendron_hederaceum plectranthus rhipsalidopsis rhipsalis saxifraga schlumbergera scindapsus sedum_morganianum selenicereus soleirolia stephanotis tradescantia vanilla monstera_dubia',
  tree: 'adenium araucaria aucuba bougainvillea callianthe camellia citrus clerodendrum codiaeum coffea euphorbia_milii fatsia ficus gardenia heptapleurum hibiscus laurus mandevilla nerium olea pachira persea pittosporum plerandra plumeria podocarpus punica radermachera rhododendron sparrmannia',
  bush: 'aloysia aphelandra artemisia begonia campanula capsicum coleus coriandrum crossandra cucumis eruca euphorbia_pulcherrima exacum fittonia fragaria gynura hydrangea hypoestes impatiens justicia kalanchoe lactuca lavandula melissa mentha ocimum origanum oxalis pachystachys pelargonium peperomia petroselinum pilea salvia sinningia solanum stevia streptocarpus strobilanthes thymus zamioculcas',
};
const known = Object.entries(looks).flatMap(([look, names]) => names.split(' ').map((name) => [name, look]));

/** The drawing that comes closest to a plant of the catalogue. */
export function pictureOf(id) {
  // The longest name wins: "euphorbia_milii" before "euphorbia".
  const fits = known.filter(([name]) => id.startsWith(name)).sort((a, b) => b[0].length - a[0].length);
  return fits[0]?.[1] ?? 'leaves';
}

const POT = '<path d="M23 59h34l-4 22a4 4 0 0 1-4 3H31a4 4 0 0 1-4-3z" fill="#c98f74"/><path d="M21 56h38a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2H21a2 2 0 0 1-2-2v-4a2 2 0 0 1 2-2z" fill="#dba588"/>';

export const pot = (picture, thirsty = false) => {
  const look = drawings[picture] ? picture : 'leaves';
  return html`<svg class="pot ${thirsty ? 'limp' : ''}" viewBox="0 0 80 88" aria-hidden="true">${unsafeSVG(`<ellipse cx="40" cy="84" rx="20" ry="3" fill="#0005"/><g class="leaves">${drawings[look]}</g>${POT}${look === 'vine' ? hanging : ''}`)}</svg>`;
};

/** Where the sensor lies while it measures: next to the pot, in the light of the window. */
export const measuringPicture = (picture) =>
  html`<svg class="scene" viewBox="0 0 260 130" aria-hidden="true">${unsafeSVG(`<rect x="14" y="8" width="66" height="96" rx="8" fill="#a9c8ec22" stroke="#a9c8ec" stroke-width="3"/><path d="M47 8v96M14 56h66" stroke="#a9c8ec" stroke-width="3"/><path d="M82 24l108 62M82 60l92 38" stroke="#f0cf8a" stroke-width="3" stroke-dasharray="2 9" stroke-linecap="round"/><rect x="176" y="92" width="26" height="22" rx="8" fill="#f3f2ef"/><circle cx="183" cy="102" r="4.500" fill="#181b22"/><path d="M6 116h248" stroke="#ffffff3d" stroke-width="3" stroke-linecap="round"/><svg x="204" y="54" width="54" height="62" viewBox="0 0 80 88">${drawings[picture] ?? drawings.leaves}${POT}</svg>`)}</svg>`;
