// Everything that moves. Rows with data-k fold in and out, so nothing below them jumps.

export const SOFT = 'cubic-bezier(.22,1,.36,1)';
const still = matchMedia('(prefers-reduced-motion: reduce)');
export const calm = () => still.matches;

const FLAT = { height: 0, minHeight: 0, paddingTop: 0, paddingBottom: 0, marginTop: 0, opacity: 0, overflow: 'hidden' };

/** Remembers the rows before the page is drawn again. */
export function rowsBefore(root) {
  if (calm() || !root) return null;
  return new Map([...root.querySelectorAll('[data-k]')].map((row) => [row.dataset.k, { row, parent: row.parentNode, after: row.previousElementSibling, height: row.offsetHeight }]));
}

/** Folds away the rows that are gone and unfolds the new ones. */
export function rowsAfter(root, before) {
  if (!before || !root) return;
  const now = new Map([...root.querySelectorAll('[data-k]')].map((row) => [row.dataset.k, row]));
  const news = [...now].filter(([key]) => !before.has(key)).map(([, row]) => row);
  for (const row of news) {
    if (news.some((other) => other !== row && other.contains(row))) continue;
    row.animate([{ ...FLAT }, { height: `${row.offsetHeight}px`, overflow: 'hidden' }], { duration: 450, easing: SOFT });
  }
  for (const [key, { row, parent, after, height }] of before) {
    if (now.has(key) || !parent.isConnected || !height) continue;
    const ghost = row.cloneNode(true);
    delete ghost.dataset.k;
    ghost.querySelectorAll('[data-k]').forEach((inner) => delete inner.dataset.k);
    ghost.inert = true;
    ghost.setAttribute('aria-hidden', 'true');
    if (after?.isConnected && after.parentNode === parent) after.after(ghost);
    else parent.prepend(ghost);
    const gone = () => ghost.remove();
    ghost.animate([{ height: `${height}px`, overflow: 'hidden' }, FLAT], { duration: 420, easing: SOFT, fill: 'forwards' }).finished.then(gone, gone);
  }
}

/** Lets a picture fly from where it was to where it is. */
export function fly(node, from) {
  if (calm() || !node || !from?.width) return;
  const to = node.getBoundingClientRect();
  node.animate([{ transformOrigin: '0 0', transform: `translate(${from.x - to.x}px,${from.y - to.y}px) scale(${from.width / to.width})` }, { transformOrigin: '0 0', transform: 'none' }], { duration: 560, easing: SOFT });
}

/** The sheet has another height now: it glides instead of jumping. */
export function glide(sheet, before) {
  const change = sheet.offsetHeight - before;
  if (!calm() && before && change) sheet.animate([{ transform: `translateY(${change}px)` }, { transform: 'none' }], { duration: 460, easing: SOFT });
}

/** Moves the sheet out. Returns what has to be cancelled before it can open again. */
export async function leave(sheet) {
  if (calm()) return [];
  const options = { duration: 320, easing: SOFT, fill: 'forwards' };
  const moves = [sheet.animate([{}, { transform: 'translateY(100%)' }], options)];
  try {
    moves.push(sheet.animate([{}, { opacity: 0 }], { ...options, pseudoElement: '::backdrop' }));
  } catch {
    // Older browsers cannot fade the backdrop.
  }
  await Promise.allSettled(moves.map((move) => move.finished));
  return moves;
}
