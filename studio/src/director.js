// Cuts the show together. Same segment, same cuts, every time.
const hash = s => { let h = 2166136261; for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return (h >>> 0) / 4294967296 }
export const STUDIO = { traffic: 'traffic' }
/** Returns shots: {s, e, cam, full?: what fills the screen} */
export function direct(seg, n, hasCams) {
  const L = seg.lines, out = [], cut = (s, cam, o = {}) => { const p = out.at(-1); if (p && s - p.s < 1.1) out.pop(); out.push({ s: Math.max(0, +s.toFixed(2)), cam, ...o }) }, r = hash(seg.id), end = seg.dur
  if (seg.kind === 'open') { cut(0, 'push', { full: 'title' }); cut(seg.lead - .35, 'push'); L.forEach(l => { if (l.shot === 'tease') cut(l.s - .12, 'main', { full: 'tease', tease: l.tease }) }) }
  else if (seg.kind === 'story' || seg.kind === 'quake') {
    const first = L.findIndex(l => l.shot !== 'wide'), a = L[first] || L[0], words = L.length; if (first > 0) cut(0, n % 2 ? 'wide' : 'main'); cut(first > 0 ? a.s - .12 : 0, 'ots', { card: true })
    const long = a.e - a.s; if (long > 8.5) cut(a.s + long * .52, 'single', { full: 'map' }); const next = L[first + 1]; if (next && words - first > 2) cut(next.s - .12, r < .5 ? 'single' : 'left', next.e - next.s > 6 || long > 8.5 ? {} : { full: 'map' }); if (words > first + 1) cut(L.at(-1).s - .12, r < .33 ? 'single' : r < .66 ? 'right' : 'left')
  } else if (seg.kind === 'traffic') {
    cut(0, 't_main', { full: 'tcard' }); cut(seg.lead - .3, L[0].e - L[0].s > 4 ? 't_low' : 't_close'); let last = null
    L.forEach((l, i) => { if (!i) return; if (l.city && l.city !== last) { last = l.city; return cut(l.s - .12, 't_two') } if (l.spot) return cut(l.s - .12, l.shot === 'cam' && hasCams(l.city) ? 't_cams' : i % 2 ? 't_screen' : 't_map'); cut(l.s - .12, i === L.length - 1 ? 't_main' : 't_close') })
  } else if (seg.kind === 'history') L.forEach((l, i) => cut(i ? l.s - .12 : 0, i ? (i % 2 ? 'right' : 'left') : 'main', l.year ? { year: l.year } : {}))
  else cut(0, { toss: 'wide', back: 'single', light: 'desk', close: 'main' }[seg.kind] || 'main'); if (seg.kind === 'close' && L.length && L[0].e > 6) cut(L[0].e - 2.5, 'wide')
  return out.map((s, i) => ({ ...s, e: out[i + 1]?.s ?? end }))
}
export const shotAt = (S, t) => { let a = S[0]; for (const s of S) if (s.s <= t) a = s; return a }
