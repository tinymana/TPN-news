// The cast: joints, eyelids, and arms that reach for real places.
import * as THREE from 'three'
import { loader, cloth, V } from './stage.js'
const Q = () => new THREE.Quaternion(), clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x))
const CLOTH = { Blue_fleece: { scale: 46, bump: 1.1, mottle: .42, fuzz: .15 }, Nose: { scale: 44, bump: 1, mottle: .4, fuzz: .14 }, Walnut_tweed: { scale: 34, bump: 1.1, mottle: .6, fuzz: .06 }, Tailoring: { scale: 38, bump: 1, mottle: .55, fuzz: .06 }, Claret: { scale: 60, bump: .4, mottle: .3, fuzz: .05 }, Indigo: { scale: 30, bump: .6, mottle: .4, fuzz: .04 },
  Marigold: { scale: 54, bump: 1.1, mottle: .4, fuzz: .14 }, Midnight_merino: { scale: 46, bump: 1, mottle: .5, fuzz: .06 }, Hot_vermilion: { scale: 50, bump: 1, mottle: .35, fuzz: .06 }, Ivory: { scale: 50, bump: 1, mottle: .3, fuzz: .06 }, Peacock: { scale: 40, bump: .8, mottle: .4, fuzz: .05 }, Kingfisher: { scale: 40, bump: .8, mottle: .4, fuzz: .05 }, Shadow: { scale: 46, bump: .8, mottle: .35, fuzz: .08 }, Foam: { scale: 70, bump: 1, mottle: .3, fuzz: .02 } }
async function load(base, file, bend) {
  const g = await loader().loadAsync(base + `assets/${file}.glb`), J = {}, root = g.scene
  root.traverse(o => { const m = /^J_(\w+?)$/.exec(o.name.trim()); if (m) J[m[1]] = o })
  root.traverse(o => { if (!o.isMesh) return; const [kind, mat] = (o.name.includes('~') ? o.name : o.parent.name).split('~'), src = o.material
    const m = new THREE.MeshStandardMaterial({ color: src.color, roughness: src.roughness ?? .8, metalness: src.metalness ?? 0, side: kind === 'nap' || /Wine|Onyx|Porcelain|Tailoring|Claret/.test(mat) ? 2 : 0, emissive: src.emissive, emissiveIntensity: src.emissiveIntensity ?? 1 })
    if (mat === 'Porcelain' && /Socket|Pupil/.test(o.name)) m.roughness = .22; if (mat === 'Onyx' && /Pupil/.test(o.name)) m.roughness = .1
    if (kind === 'nap') { m.roughness = 1; m.color.multiplyScalar(1.1) } else if (kind === 'patch') { const t = new THREE.TextureLoader().load(base + 'assets/plate.webp'); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8; o.material = new THREE.MeshBasicMaterial({ map: t, transparent: true, color: 0xd8d8d8 }); return } else if (CLOTH[mat]) cloth(m, o, { ...CLOTH[mat], bend: kind === 'ankle' ? bend : null })
    o.material = m; o.castShadow = kind !== 'nap' && kind !== 'legs'; o.receiveShadow = true; o.frustumCulled = false })
  return { root, J }
}
/** Eyelids: felt shells that sit clear of the eye, so a blink really closes. */
function lids(J, parent, rad, color, at) {
  const out = {}
  for (const s of ['L', 'R']) { const p = new THREE.Group(); p.position.copy(at[s]); p.scale.set(rad[0] * 1.07, rad[1] * 1.07, rad[2] * 1.22); p.quaternion.copy(J['Socket_' + s].quaternion)
    const mk = k => { const mt = new THREE.MeshStandardMaterial({ color: color.clone().multiplyScalar(k), roughness: .85, side: 2 }), o = new THREE.Mesh(new THREE.SphereGeometry(1, 36, 16, 0, Math.PI * 2, 0, Math.PI / 2), mt); o.castShadow = o.receiveShadow = true; const n = new THREE.Group(); n.add(o); cloth(mt, o, { scale: 13, bump: .5, mottle: .4, fuzz: .08 }); p.add(n); return n }
    out[s] = { up: mk(.95), low: mk(.85) }; parent.add(p) }
  return c => { for (const s of ['L', 'R']) { const L = out[s]; L.up.visible = c > .04; L.low.visible = c > .25; L.up.rotation.x = -1.35 + c * 2.62; L.low.rotation.x = Math.PI - .45 - Math.max(0, c - .25) * .55 } }
}
const gaze = (J, rest, rad, gx, gy) => { for (const s of ['L', 'R']) { const dx = clamp(gx, -1, 1) * rad[0] * .42, dy = clamp(gy, -1, 1) * rad[1] * .4; J['Pupil_' + s].rotation.set(-dy / rad[2] * .8, dx / rad[2] * .8, 0) } }
export async function loadAnchor(base) {
  const { root, J } = await load(base, 'anchor'), RAD = [.285, .264, .222], blue = new THREE.Color(.03, .25, .76)
  const at = { L: J.Socket_L.position.clone(), R: J.Socket_R.position.clone() }, lid = lids(J, J.Head, RAD, new THREE.Color(.128, .13, .426), at)
  root.updateMatrixWorld(true); const pos = o => o.getWorldPosition(V()), rq = o => o.getWorldQuaternion(Q()), arm = {}, sp0 = pos(J.Spine), sq0 = rq(J.Spine), head0 = J.Head.position.clone(), spl = J.Spine.position.clone(), lash0 = { L: J.Lash_L.position.clone(), R: J.Lash_R.position.clone() }, rest = {}
  for (const s of ['L', 'R']) { const S = J['Shoulder_' + s], E = J['Elbow_' + s], W = J['Wrist_' + s]; arm[s] = { S, E, W, s0: pos(S), e0: pos(E), w0: pos(W), qS: rq(S), qE: rq(E), qW: rq(W), l1: pos(S).distanceTo(pos(E)), l2: pos(E).distanceTo(pos(W)) } }
  const bq = Q(), T = V(), S = V(), d = V(), n = V(), E0 = V(), u = V(), v = V(), q1 = Q(), q2 = Q(), q3 = Q(), t1 = Q()
  function reach(s, h) { // hands rest on the desk while the body leans; with weight they go to a real point
    const a = arm[s], sg = s === 'L' ? -1 : 1, w = h.w || 0; T.copy(a.w0); if (h.t) T.lerp(h.t, w)
    S.copy(a.s0).sub(sp0).applyQuaternion(bq).add(sp0).add(u.copy(J.Spine.position).sub(spl)); d.subVectors(T, S); let L = d.length(); const mx = (a.l1 + a.l2) * .985; if (L > mx) { T.copy(S).addScaledVector(d, mx / L); L = mx } d.normalize()
    const c = clamp((a.l1 * a.l1 + L * L - a.l2 * a.l2) / (2 * a.l1 * L), -1, 1), sn = Math.sqrt(1 - c * c); n.subVectors(a.e0, a.s0).applyQuaternion(bq); n.x += sg * (h.out || 0) * w; n.addScaledVector(d, -n.dot(d)).normalize(); E0.copy(S).addScaledVector(d, a.l1 * c).addScaledVector(n, a.l1 * sn)
    q1.setFromUnitVectors(u.subVectors(a.e0, a.s0).normalize(), v.subVectors(E0, S).normalize()).multiply(a.qS); q2.setFromUnitVectors(u.subVectors(a.w0, a.e0).normalize(), v.subVectors(T, E0).normalize()).multiply(a.qE); q3.copy(a.qW); if (h.q) q3.slerp(t1.copy(h.q).multiply(a.qW), w)
    a.S.quaternion.copy(t1.copy(bq).multiply(sq0).invert().multiply(q1)); a.E.quaternion.copy(t1.copy(q1).invert().multiply(q2)); a.W.quaternion.copy(t1.copy(q2).invert().multiply(q3)) }
  function pose(p) {
    bq.setFromEuler(new THREE.Euler(p.lean, p.twist, p.sway, 'YXZ')); J.Spine.quaternion.copy(bq).multiply(sq0); J.Spine.position.copy(spl); J.Spine.position.y += p.breathe || 0
    J.Head.rotation.set(p.nod, p.yaw, p.roll, 'YXZ'); J.Head.position.copy(head0); J.Head.position.y += p.bob || 0; J.Jaw.rotation.set(.03 + .56 * p.jaw, 0, 0)
    gaze(J, rest, RAD, p.gx, p.gy); const c = clamp(Math.max(p.lid, p.squint * .4)); lid(c)
    for (const [s, k] of [['L', p.browL], ['R', p.browR]]) { const l = J['Lash_' + s]; l.position.copy(lash0[s]); l.position.y += k * .05 - c * .16; l.position.z += c * .07; l.rotation.z = (s === 'L' ? 1 : -1) * p.tilt * .2; J['Lid_' + s].position.y = k * .03; J['Lid_' + s].visible = c < .5 }
    root.updateMatrixWorld(true); for (const s of ['L', 'R']) reach(s, p.hands[s]) }
  return { root, J, arm, pose }
}
export async function loadDash(base) {
  const bend = { value: new THREE.Matrix4() }, { root, J } = await load(base, 'dash', bend), RAD = [.455, .495, .435]
  const at = { L: J.Socket_L.position.clone(), R: J.Socket_R.position.clone() }, lid = lids(J, J.Head, RAD, new THREE.Color(1, .36, .02), at); root.position.set(-2.42, 1.083, 0); root.rotation.y = .16
  const head0 = J.Head.position.clone(), brow = { L: J.Brow_L.position.clone(), R: J.Brow_R.position.clone() }, inv = J.Head.matrix.clone(); J.Head.updateMatrix(); inv.copy(J.Head.matrix).invert()
  function pose(p) { // the whole sock stretches, squashes and leans, and the ankle follows the head
    J.Head.position.copy(head0); J.Head.position.x += p.sway; J.Head.position.y += p.hop; J.Head.position.z += p.lean; J.Head.rotation.set(p.nod, p.yaw, p.roll - p.sway * .35, 'YXZ'); const k = 1 + p.hop * .22; J.Head.scale.set(1 / Math.sqrt(k), k, 1 / Math.sqrt(k))
    J.Jaw.rotation.set(.04 + .58 * p.jaw, 0, 0); J.Head.updateMatrix(); bend.value.multiplyMatrices(J.Head.matrix, inv); gaze(J, null, RAD, p.gx, p.gy); lid(clamp(Math.max(p.lid, p.squint * .4)))
    for (const [s, v] of [['L', p.browL], ['R', p.browR]]) { J['Brow_' + s].position.copy(brow[s]); J['Brow_' + s].position.y += v * .12; J['Brow_' + s].rotation.z = (s === 'L' ? 1 : -1) * p.tilt * .35 } }
  return { root, J, pose }
}
