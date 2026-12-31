import { html } from 'lit';
import { unsafeSVG } from 'lit/directives/unsafe-svg.js';
import { drawings } from './drawings.js';

// What an own plant can look like, and which drawing stands for it.
const kinds = {
  leaves: 'philodendron_hederaceum',
  bush: 'peperomia_obtusifolia',
  swords: 'dracaena_trifasciata',
  lily: 'spathiphyllum_wallisii',
  rosette: 'echeveria_elegans',
  orchid: 'phalaenopsis',
  cactus: 'cereus_repandus',
  palm: 'howea_forsteriana',
  fern: 'nephrolepis_exaltata',
  vine: 'epipremnum_aureum',
  tree: 'ficus_benjamina',
};
export const pictures = Object.keys(kinds);

// Plants without a drawing of their own borrow the one that comes closest.
const alike = {
  adenium_obesum: 'euphorbia_milii plumeria',
  adiantum_raddianum: 'asparagus pellaea polyscias_fruticosa',
  aglaonema_commutatum: 'ledebouria pilea_cadierei',
  allium_schoenoprasum: 'cymbopogon',
  alocasia_amazonica: 'alocasia anthurium philodendron_gloriosum',
  aloe_vera: 'gasteria',
  asplenium_nidus: 'aspidistra asplenium microsorum',
  begonia_maculata: 'begonia',
  capsicum_annuum: 'punica',
  cereus_repandus: 'cactaceae cephalocereus',
  chlorophytum_comosum: 'acorus billbergia callisia_fragrans ophiopogon',
  citrus_limon: 'citrus',
  codiaeum_variegatum: 'aucuba pachystachys',
  coffea_arabica: 'gardenia',
  coleus_scutellarioides: 'pilea_involucrata',
  cordyline_fruticosa: 'cryptanthus',
  crassula_ovata: 'cotyledon crassula kalanchoe_daigremontiana kalanchoe_tomentosa portulacaria sedum_rubrotinctum',
  curio_rowleyanus: 'curio',
  dieffenbachia_seguine: 'dracaena_surculosa',
  dionaea_muscipula: 'drosera nepenthes sarracenia',
  dracaena_marginata: 'cyperus',
  dracaena_sanderiana: 'zingiber',
  echeveria_elegans: 'aeonium graptopetalum pachyphytum pinguicula',
  epipremnum_aureum: 'vanilla',
  euphorbia_trigona: 'euphorbia orbea selenicereus',
  ficus_benjamina: 'araucaria ficus_binnendijkii radermachera',
  ficus_lyrata: 'ficus_carica sparrmannia',
  fittonia_albivenis: 'episcia hypoestes',
  goeppertia_makoyana: 'ctenanthe goeppertia ludisia stromanthe',
  guzmania_lingulata: 'aechmea neoregelia vriesea',
  hedera_helix: 'cissus_alata ficus_pumila jasminum passiflora plectranthus',
  heptapleurum_arboricola: 'fatsia plerandra',
  hibiscus_rosa_sinensis: 'callianthe camellia justicia mandevilla',
  hippeastrum: 'clivia',
  howea_forsteriana: 'caryota chamaerops cocos cycas livistona phoenix rhapis',
  hoya_carnosa: 'hoya stephanotis',
  hydrangea_macrophylla: 'medinilla',
  kalanchoe_blossfeldiana: 'crossandra',
  kroenleinia_grusonii: 'astrophytum echinopsis euphorbia_obesa gymnocalycium mammillaria parodia rebutia',
  mentha: 'aloysia melissa salvia_officinalis',
  monstera_adansonii: 'monstera_dubia',
  musa_acuminata: 'curcuma_longa',
  nephrolepis_exaltata: 'blechnum cyrtomium davallia phlebodium pteris',
  ocimum_basilicum: 'eruca lactuca stevia',
  olea_europaea: 'laurus',
  opuntia_ficus_indica: 'opuntia',
  pelargonium_zonale: 'fragaria',
  peperomia_obtusifolia: 'peperomia_caperata pittosporum',
  peperomia_rotundifolia: 'dischidia muehlenbeckia peperomia_prostrata saxifraga',
  petroselinum_crispum: 'anethum coriandrum',
  phalaenopsis: 'cattleya cymbidium dendrobium miltoniopsis oncidium paphiopedilum vanda vuylstekeara',
  philodendron_birkin: 'aphelandra',
  philodendron_hederaceum: 'aeschynanthus columnea homalomena philodendron_melanochrysum',
  pilea_peperomioides: 'peperomia_polybotrya polyscias_scutellaria',
  rhododendron_simsii: 'bougainvillea clerodendrum impatiens nerium',
  salvia_rosmarinus: 'artemisia podocarpus',
  schlumbergera_truncata: 'disocactus epiphyllum hatiora rhipsalidopsis rhipsalis',
  scindapsus_pictus: 'cissus_discolor',
  sedum_morganianum: 'hoya_linearis',
  solanum_lycopersicum: 'cucumis',
  soleirolia_soleirolii: 'callisia_repens selaginella',
  strelitzia_reginae: 'strelitzia',
  streptocarpus_ionanthus: 'campanula exacum sinningia streptocarpus',
  thymus_vulgaris: 'origanum',
  tradescantia_zebrina: 'gynura strobilanthes tradescantia',
  yucca_gigantea: 'dracaena_fragrans pachypodium',
  zamioculcas_zamiifolia: 'mimosa zamia',
  zantedeschia: 'curcuma_alismatifolia',
};
const borrowed = Object.entries(alike).flatMap(([picture, names]) => names.split(' ').map((name) => [name, picture]));

/** The drawing for a plant of the catalogue: its own or the one that comes closest. */
export function pictureOf(id) {
  if (Object.hasOwn(drawings, id)) return id;
  // The longest name wins: "euphorbia_milii" before "euphorbia".
  const fits = borrowed.filter(([name]) => id.startsWith(name)).sort((a, b) => b[0].length - a[0].length);
  return fits[0]?.[1] ?? 'leaves';
}

const POT =
  '<path d="M31 82h38l-4 22a4 4 0 0 1-4 3.300H39a4 4 0 0 1-4-3.300z" fill="#cf9477"/><path d="M52 82h17l-4 22a4 4 0 0 1-4 3.300h-9z" fill="#b97f64"/><rect x="28" y="76" width="44" height="9" rx="3" fill="#e0aa8c"/><path d="M52 76h17a3 3 0 0 1 3 3v3a3 3 0 0 1-3 3H52z" fill="#cf9477"/>';

// Drawn once and then kept, because the same plant is on many pages.
const drawn = new Map();
function inside(picture) {
  const name = kinds[picture] ?? (Object.hasOwn(drawings, picture) ? picture : kinds.leaves);
  if (!drawn.has(name)) {
    const { up, over } = drawings[name];
    drawn.set(name, `<ellipse cx="50" cy="106.500" rx="24" ry="3" fill="#0005"/><g class="leaves">${up?.() ?? ''}</g>${POT}${over?.() ?? ''}`);
  }
  return drawn.get(name);
}

export const pot = (picture, thirsty = false) => html`<svg class="pot ${thirsty ? 'limp' : ''}" viewBox="0 0 100 110" aria-hidden="true">${unsafeSVG(inside(picture))}</svg>`;

/** The same as an image. Long lists stay light, because the page does not hold every single leaf. */
const images = new Map();
export function thumb(picture) {
  if (!images.has(picture)) images.set(picture, `data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 110" width="200" height="220">${inside(picture)}</svg>`)}`);
  return html`<img class="pot" alt="" loading="lazy" decoding="async" src=${images.get(picture)} />`;
}

/** Where the sensor lies while it measures: next to the pot, in the light of the window. */
export const measuringPicture = (picture) =>
  html`<svg class="scene" viewBox="0 0 260 130" aria-hidden="true">${unsafeSVG(`<rect x="14" y="8" width="66" height="96" rx="8" fill="#a9c8ec22" stroke="#a9c8ec" stroke-width="3"/><path d="M47 8v96M14 56h66" stroke="#a9c8ec" stroke-width="3"/><path d="M82 24l108 62M82 60l92 38" stroke="#f0cf8a" stroke-width="3" stroke-dasharray="2 9" stroke-linecap="round"/><rect x="172" y="92" width="26" height="22" rx="8" fill="#f3f2ef"/><circle cx="179" cy="102" r="4.500" fill="#181b22"/><path d="M6 116h248" stroke="#ffffff3d" stroke-width="3" stroke-linecap="round"/><svg x="194" y="50" width="62" height="68" viewBox="0 0 100 110">${inside(picture)}</svg>`)}</svg>`;
