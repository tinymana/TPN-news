// The performance. Every pose comes from the script and the clock, so it can be replayed or filmed.
import * as THREE from 'three'
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ss = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x) }, lerp = (a, b, t) => a + (b - a) * t
const hash = n => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x) }, w = (t, f, p = 0) => Math.sin(t * f + p), noise = (t, s) => .5 * w(t, .71, s) + .3 * w(t, 1.33, s * 2.1) + .2 * w(t, 2.17, s * 3.7)
const E = (x, y, z) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z, 'YXZ')), V = (x, y, z) => new THREE.Vector3(x, y, z)
const MOOD = { grave: { amp: .42, brow: -.35, tilt: -.5, squint: .3, nod: .03, hands: 0 }, plain: { amp: .8, brow: .1, tilt: 0, squint: 0, nod: 0, hands: .8 }, warm: { amp: 1.15, brow: .55, tilt: .25, squint: 0, nod: -.02, hands: 1 }, bright: { amp: 1.3, brow: .7, tilt: .1, squint: 0, nod: -.03, hands: 1 } }
const blink = (seg, seed) => { const out = []; let x = .5 + hash(seed); while (x < seg.dur) { out.push(x); if (hash(x * 9 + seed) < .16) out.push(x + .26); x += 2 + hash(x * 3.3 + seed) * 3 } return t => { let m = 0; for (const b of out) { const d = Math.abs(t - b - .08); if (d < .14) m = Math.max(m, clamp(1.35 - d / .09)) } return m } }
const speaking = (L, who) => t => { const l = L.find(l => l.who === who && t > l.s - .2 && t < l.e + .3); return [l, l ? ss(l.s - .2, l.s + .15, t) * (1 - ss(l.e, l.e + .3, t)) : 0] }
export function anchorActor(seg, arm) {
  const seed = hash(seg.id.length * 7.7 + seg.id.charCodeAt(seg.id.length - 1)) * 40 + 3, L = seg.lines, lids = blink(seg, seed), now = speaking(L, 'anchor'), side = seg.kind === 'toss' || seg.kind === 'back'
  // he looks down at his notes between stories, the way anchors do
  const notes = seg.kind === 'story' && L.length ? [[L.at(-1).e + .05, L.at(-1).e + 1.2]] : [], beats = []; for (const l of L) { let x = l.s + .5 + hash(l.s + seed) * .8; while (x < l.e - .7) { beats.push([x, hash(x * 5 + seed)]); x += 1.7 + hash(x + seed) * 1.8 } }
  return (t, mouth) => { const [l, on] = now(t), M = MOOD[l?.mood] || MOOD.plain, m = mouth(t), pm = mouth(t - .1), amp = lerp(.35, M.amp, on)
    let down = 0; for (const [a, b] of notes) down = Math.max(down, ss(a, a + .25, t) * (1 - ss(b - .3, b, t))); const off = side ? ss(L.at(-1).e - .9, L.at(-1).e - .3, t) * (seg.kind === 'toss' ? 1 : 0) + (seg.kind === 'back' ? 1 - ss(.1, .7, t) : 0) : 0
    let nodBeat = 0, gl = 0, gr = 0; for (const [x, h] of beats) { nodBeat += (h < .6 ? 1 : -.4) * Math.exp(-(((t - x) / .16) ** 2)); if (M.hands && h > .42) { const k = ss(x - .25, x + .1, t) * (1 - ss(x + .7, x + 1.3, t)) * M.hands; h > .7 ? gl = Math.max(gl, k) : gr = Math.max(gr, k); if (h > .88) gr = Math.max(gr, k) } }
    const P = { jaw: m, yaw: .05 * noise(t, seed) * amp - off * .62, nod: M.nod * on + .03 * noise(t * 1.2, seed + 4) - (m - pm) * .05 * amp + m * .03 * amp + nodBeat * .055 * amp + down * .34, roll: .035 * noise(t * .8, seed + 9) * amp, bob: m * .012, lean: .02 + .03 * on * amp + .008 * w(t, 1.5, seed), twist: .02 * noise(t * .5, seed) - off * .16, sway: .01 * noise(t * .6, seed + 2), breathe: .008 * w(t, 1.5), lid: Math.max(lids(t), down * .55), squint: M.squint * on, browL: M.brow * on + nodBeat * .35 * amp, browR: M.brow * on + nodBeat * .35 * amp, tilt: M.tilt * on, gx: clamp(-off * 1.2 + .16 * Math.sign(w(t, 1.9, seed)) * hash(Math.floor(t * .9) + seed)), gy: -down * 1.1 + .05, hands: { L: { w: 0 }, R: { w: 0 } } }
    P.gx = -off * 1.1 + .1 * Math.sign(w(t, 1.9, seed)) * hash(Math.floor(t * .9) + seed)
    for (const [s, k, x] of [['L', gl, -1], ['R', gr, 1]]) if (k > .001) { const e = w(t, 4.4, x), f = .4 + m * .6; P.hands[s] = { t: V(x * (1.02 + .08 * w(t, 2.1, x)), 2.62 + .14 * e * f, 1.62), q: E(-.95, x * .5, x * (.3 + .15 * e * f)), out: .5, w: k } }
    else { const r = arm[s].w0, k = on * clamp(noise(t * .9, seed + x) * .9) * amp * .7; P.hands[s] = { t: V(r.x, r.y + .09 + .03 * m, r.z), q: E(-.22, 0, 0), w: k, out: 0 } }
    return P }
}
export function dashActor(seg) {
  const seed = 5.3, L = seg.lines, lids = blink(seg, seed), now = speaking(L, 'dash'); const shotSide = l => l && (l.spot || l.city) ? 1 : 0
  return (t, mouth) => { const [l, on] = now(t), M = MOOD[l?.mood] || MOOD.plain, m = mouth(t), pm = mouth(t - .08), amp = lerp(.5, M.amp, on); let to = 0; if (shotSide(l)) to = ss(l.s + .25, l.s + .6, t) * (1 - ss(l.s + 1.5, l.s + 2, t)); const i = l ? L.indexOf(l) : 0, enter = seg.lead ? 1 - ss(seg.lead - .5, seg.lead + .15, t) : 0
    const beat = Math.abs(w(t, 3.6 + .4 * hash(i))), hop = (.05 * beat + m * .09) * on * amp + .02 * w(t, 2, 1)
    return { jaw: Math.min(1, m * 1.12), yaw: -.14 + .11 * noise(t * 1.4, seed) * amp + to * .62, nod: -.02 + .07 * noise(t * 1.7, seed + 4) * amp - (m - pm) * .12 * amp, roll: .1 * noise(t * 1.1, seed + 9) * amp + .07 * w(t, 1.8) * on * amp, sway: .13 * noise(t * .9, seed + 2) * amp, lean: .12 * on + .08 * w(t, 1.2) * on, hop: hop - enter * 1.2, lid: lids(t), squint: 0, gx: to * 1.1 + .14 * Math.sign(w(t, 2.3, seed)) * hash(Math.floor(t * 1.2)), gy: .05, browL: M.brow * on + m * .5 + to * .4, browR: M.brow * on + m * .3, tilt: M.tilt * on } }
}
/** How far open the mouth is, from the recording itself. */
export function envelope(buf) {
  const a = buf.getChannelData(0), sr = buf.sampleRate, n = Math.round(sr / 50), N = Math.ceil(a.length / n), e = new Float32Array(N); let lo = 0, hp = 0, px = 0; const kl = Math.exp(-2 * Math.PI * 3000 / sr), kh = Math.exp(-2 * Math.PI * 180 / sr)
  for (let i = 0; i < N; i++) { let s = 0; for (let j = i * n; j < Math.min(a.length, i * n + n); j++) { hp = kh * (hp + a[j] - px); px = a[j]; lo = hp * (1 - kl) + lo * kl; s += lo * lo } e[i] = Math.sqrt(s / n) }
  const ref = [...e].filter(x => x > .004).sort((x, y) => x - y), r = ref[Math.floor(ref.length * .88)] || 1; let y = 0; for (let i = 0; i < N; i++) { const x = clamp((e[i] / r - .07) / .93, 0, 1.08) ** .72; y += (x - y) * (x > y ? .78 : .5); e[i] = x > .03 ? Math.min(1, y) : y *= .7 } return e
}
/** A stand-in mouth for lines with no recording: opens on the vowels. */
export function guess(text, dur) { const N = Math.ceil(dur * 50), e = new Float32Array(N), s = text.toLowerCase(); let y = 0; for (let i = 0; i < N; i++) { const c = s[Math.floor(i / N * s.length)] || ' ', x = /[ao]/.test(c) ? .95 : /[eiu]/.test(c) ? .6 : /[mbp .,;:]/.test(c) ? 0 : .3; y += (x - y) * (x > y ? .5 : .42); e[i] = y } return e }
