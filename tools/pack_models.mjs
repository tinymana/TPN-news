// Shrinks the raw Blender exports for the web: fewer triangles where nobody will see it, then quantize and compress.   node tools/pack_models.mjs <work dir>
import { NodeIO } from '@gltf-transform/core'
import { EXTMeshoptCompression, KHRMeshQuantization, KHRMaterialsEmissiveStrength } from '@gltf-transform/extensions'
import { weld, simplifyPrimitive, quantize, reorder, dedup, prune } from '@gltf-transform/functions'
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer'
import fs from 'node:fs'
const W = process.argv[2] || 'work', A = 'studio/assets/'; await MeshoptEncoder.ready; await MeshoptSimplifier.ready
const io = new NodeIO().registerExtensions([EXTMeshoptCompression, KHRMeshQuantization, KHRMaterialsEmissiveStrength]).registerDependencies({ 'meshopt.encoder': MeshoptEncoder })
const KEEP = { hair: [.6, .004], sock: [.16, .002], ankle: [.16, .002] }
async function pack(src, dst, bits) {
  if (!fs.existsSync(src)) return console.log('skipped', src)
  const d = await io.read(src); await d.transform(dedup(), weld())
  for (const n of d.getRoot().listNodes()) { const m = n.getMesh(), k = KEEP[n.getName().split('~')[0]] || (/merino~Root/.test(n.getName()) && [.3, .002]); if (m && k) for (const p of m.listPrimitives()) simplifyPrimitive(p, { simplifier: MeshoptSimplifier, ratio: k[0], error: k[1] }) }
  let tri = 0; for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) tri += p.getIndices().getCount() / 3
  await d.transform(prune({ keepAttributes: true, keepLeaves: true }), reorder({ encoder: MeshoptEncoder }), quantize({ quantizePosition: bits, quantizeNormal: 10, quantizeTexcoord: 16 }))
  d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER })
  await io.write(dst, d); console.log(dst, Math.round(tri), 'triangles', (fs.statSync(dst).size / 1e6).toFixed(2), 'MB')
}
await pack(`${W}/cast/anchor_raw.glb`, A + 'anchor.glb', 14); await pack(`${W}/cast/dash_raw.glb`, A + 'dash.glb', 14)
await pack(`${W}/set/set_raw.glb`, A + 'news_set.glb', 16); await pack(`${W}/tset/set_raw.glb`, A + 'traffic_set.glb', 16)
