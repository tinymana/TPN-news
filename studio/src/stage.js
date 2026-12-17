// Two studios, the light in them, and the cameras.
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z)
export const phone = /iPhone|iPad|Android/i.test(navigator.userAgent) || (navigator.maxTouchPoints > 1 && /Mac/.test(navigator.userAgent))
export const b = (x, y, z) => V(x, z, -y)                                        // Blender's axes to the web's
{ const m = 'color = agxDefaultContrastApprox( color );', cc = THREE.ShaderChunk    // the Blender files use AgX with medium high contrast
  cc.tonemapping_pars_fragment = cc.tonemapping_pars_fragment.replace(m, m + '\n color = pow(max(color, vec3(0.)), vec3(1.27)); float lk = dot(color, vec3(.2126, .7152, .0722)); color = max(vec3(0.), lk + 1.22 * (color - lk));') }
const NOISE = `
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float vn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fb(vec3 p){return (vn(p)+.5*vn(p*2.03+7.1))/1.5;}`
const _m = new THREE.Matrix4()
/** Felt, tweed and yarn: fine grain in colour and surface that fades out before it can shimmer. bend: a sock that follows the head. */
export function cloth(m, mesh, { scale = 46, bump = 1, mottle = .34, fuzz = .1, bend = null } = {}) {
  mesh.updateMatrix(); const loc = mesh.matrix.clone()
  m.onBeforeCompile = s => { s.uniforms.uLoc = { value: loc }; s.uniforms.uNm = { value: mesh.userData.nm = new THREE.Matrix3() }; if (bend) { s.uniforms.uBend = bend; s.uniforms.uLocInv = { value: loc.clone().invert() } }
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform mat4 uLoc;varying vec3 vObj;' + (bend ? 'uniform mat4 uBend,uLocInv;' : '')).replace('#include <begin_vertex>', '#include <begin_vertex>\nvObj=(uLoc*vec4(position,1.)).xyz;' + (bend ? 'float bw=smoothstep(.55,3.05,vObj.y);bw=bw*bw*(1.5-.5*bw);transformed=mix(transformed,(uLocInv*uBend*uLoc*vec4(position,1.)).xyz,bw);' : ''))
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vObj;uniform mat3 uNm;' + NOISE + 'float gn,fd;')
      .replace('#include <color_fragment>', `#include <color_fragment>\nvec3 q=vObj*${scale.toFixed(1)};fd=1.-smoothstep(.35,1.5,length(fwidth(q)));gn=fb(q);float big=fb(vObj*4.5);diffuseColor.rgb*=1.+${mottle.toFixed(2)}*((gn-.5)*1.7*max(fd,.12)+(big-.5)*.5);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\nif(fd>.01){vec3 o=vec3(.4,0,0);vec3 g=vec3(fb(q+o.xyy)-gn,fb(q+o.yxy)-gn,fb(q+o.yyx)-gn)*${(bump * 1.25).toFixed(2)};vec3 gv=uNm*g;normal=normalize(normal-fd*(gv-dot(gv,normal)*normal));}`)
      .replace('#include <opaque_fragment>', `float rim=pow(1.-saturate(dot(normal,normalize(vViewPosition))),3.);outgoingLight+=diffuseColor.rgb*rim*${fuzz.toFixed(2)}*(reflectedLight.directDiffuse+reflectedLight.indirectDiffuse)*8.;\n#include <opaque_fragment>`) }
  mesh.onBeforeRender = (r, sc, cam) => { if (mesh.userData.nm) mesh.userData.nm.setFromMatrix4(_m.multiplyMatrices(cam.matrixWorldInverse, mesh.parent.matrixWorld)) }
  m.customProgramCacheKey = () => ['cloth', scale, bump, mottle, fuzz, !!bend].join(); return m
}
export const loader = () => { const l = new GLTFLoader(); l.setMeshoptDecoder(MeshoptDecoder); return l }
const fov = lens => 2 * Math.atan(18 / lens * 9 / 16) * 180 / Math.PI
const C = (p, t, lens, p2 = p, t2 = t) => ({ p: b(...p), t: b(...t), fov: fov(lens), p2: b(...p2), t2: b(...t2) })
// main, single, wide, t_main, t_map and t_close start from the cameras in the Blender files
export const CAMS = {
  main: C([0, -16, 4.85], [0, 0, 3.41], 53, [.25, -15.6, 4.8], [0, 0, 3.43]), wide: C([-1.6, -16.4, 5.5], [0, 0, 3.2], 39, [1.2, -15.8, 5.2], [0, 0, 3.2]), single: C([0, -13, 4.35], [0, 0, 3.72], 73, [.12, -12.6, 4.35], [0, 0, 3.75]),
  ots: C([0, -13, 4.4], [1.52, 0, 3.72], 68, [.08, -12.7, 4.4], [1.55, 0, 3.74]), push: C([.2, -14.5, 4.6], [0, 0, 3.55], 60, [0, -11.6, 4.4], [0, 0, 3.92]), close: C([-.2, -11.5, 4.5], [0, 0, 4.15], 88, [0, -11.2, 4.5], [0, 0, 4.17]),
  left: C([-5.6, -11.8, 4.6], [.1, -.2, 3.72], 60, [-5.0, -12, 4.6], [.1, -.2, 3.74]), right: C([5.2, -12, 4.7], [-.1, -.2, 3.72], 60, [4.6, -12.1, 4.7], [-.1, -.2, 3.74]), desk: C([-3.8, -10.4, 3.2], [.2, -.4, 3.55], 46, [-2.6, -10.8, 3.3], [.1, -.4, 3.6]),
  t_main: C([0, -17.7, 4.45], [0, 0, 3.42], 44, [.3, -17.2, 4.45], [0, 0, 3.44]), t_close: C([-2.43, -11, 4.79], [-2.42, 0, 4.36], 52, [-2.3, -10.7, 4.75], [-2.42, 0, 4.38]), t_two: C([-.6, -13.6, 4.4], [.2, 0, 3.95], 50, [-.2, -13.2, 4.4], [.35, 0, 3.95]),
  t_map: C([2.6, -9.4, 3.9], [2.98, 2.1, 3.88], 41, [2.75, -8.9, 3.9], [3.04, 2.1, 3.88]), t_screen: C([3.3, -9.0, 3.95], [3.1, 2.13, 3.88], 40, [3.2, -8.6, 3.95], [3.08, 2.13, 3.88]), t_cams: C([-4.6, -6.6, 4.0], [-5.75, 1.9, 4.0], 47, [-4.8, -5.2, 4.1], [-5.8, 1.9, 4.05]), t_low: C([-5.4, -11.4, 2.4], [-2.0, 0, 3.95], 43, [-4.9, -11.6, 2.6], [-2.1, 0, 3.98]),
}
async function studio(base, R, name, lampsOn) {
  const scene = new THREE.Scene(); scene.background = new THREE.Color(.0015, .004, .012)
  const [g, bake, env] = await Promise.all([loader().loadAsync(base + `assets/${name}_set.glb`), new THREE.TextureLoader().loadAsync(base + `assets/${name}_light${phone ? '_small' : ''}.webp`), new HDRLoader().loadAsync(base + `assets/${name}_env.hdr`)])
  bake.flipY = false; bake.colorSpace = THREE.NoColorSpace; bake.anisotropy = 8
  env.mapping = THREE.EquirectangularReflectionMapping; const pm = new THREE.PMREMGenerator(R); scene.environment = pm.fromEquirectangular(env).texture; env.dispose(); pm.dispose()
  const screens = {}, pin = { value: new THREE.Vector4(0, 0, 0, 0) }, tick = { value: 0 }
  g.scene.traverse(o => { if (!o.isMesh) return; const src = o.material, up = n => /^(SET|GLOW|WORLD|SCREEN|PLATE)/.test(n.name) || !n.parent ? n : up(n.parent), top = up(o).name
    if (/patch/i.test(o.name + o.parent?.name)) { const t = new THREE.TextureLoader().load(base + 'assets/plate.webp'); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8; o.material = new THREE.MeshBasicMaterial({ map: t, transparent: true, toneMapped: false, color: 0xd6d6d6 }); return }
    if (top.startsWith('SET')) { const m = o.material = new THREE.MeshStandardMaterial({ color: src.color, roughness: src.roughness, metalness: src.metalness, map: bake, emissive: src.emissive, emissiveIntensity: src.emissiveIntensity ?? 1 })
      m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', 'vec3 baked=pow(texture2D(map,vMapUv).rgb,vec3(2.4))*4.0;').replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directDiffuse=baked;reflectedLight.indirectDiffuse=vec3(0.);') } }
    else if (top.startsWith('GLOW')) o.material = new THREE.MeshBasicMaterial({ color: src.emissive.clone().multiplyScalar(src.emissiveIntensity || 1) })
    else if (top.startsWith('WORLD')) { // the LED map: each story's place lights up red and sends out a ring
      const m = o.material = new THREE.MeshBasicMaterial({ color: src.emissive.clone().multiplyScalar((src.emissiveIntensity || 1) * 1.12) })
      m.onBeforeCompile = s => { s.uniforms.uPin = pin; s.uniforms.uT = tick; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvP=(modelMatrix*vec4(position,1.)).xyz;')
        s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;uniform vec4 uPin;uniform float uT;').replace('#include <color_fragment>', '#include <color_fragment>\nfloat d=distance(vP.xy,uPin.xy),r=fract(uT*.45)*1.5;float k=smoothstep(.34,.1,d)+smoothstep(.13,.0,abs(d-r))*(1.-r/1.5)*.8;diffuseColor.rgb=mix(diffuseColor.rgb,vec3(1.9,.09,.07),clamp(k,0.,1.)*uPin.w);') } }
    else if (top.startsWith('PLATE')) { const t = new THREE.TextureLoader().load(base + 'assets/plate.webp'); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8; o.material = new THREE.MeshBasicMaterial({ map: t, transparent: true, toneMapped: false }) }
    else { o.material = new THREE.MeshBasicMaterial({ color: 0x02050c, toneMapped: false }); screens[top.replace('SCREEN_', '')] = o } })
  scene.add(g.scene)
  const spot = (E, c, p, d, size, sh) => { const l = new THREE.SpotLight(new THREE.Color(...c), E / Math.PI, 0, 1.0, 1, 2); l.position.copy(b(...p)); l.target.position.copy(b(p[0] + d[0] * 5, p[1] + d[1] * 5, p[2] + d[2] * 5)); scene.add(l, l.target); if (sh && (!phone || sh > 1)) { l.castShadow = true; l.shadow.mapSize.setScalar(phone ? 1024 : 2048); l.shadow.camera.near = 2; l.shadow.camera.far = 22; l.shadow.bias = -.0005; l.shadow.normalBias = .03; l.shadow.radius = 6 } return l }
  lampsOn(spot); const texs = {}
  const setScreen = (k, cv) => { const m = screens[k]; if (!m) return; let t = texs[k]; if (!t) { t = texs[k] = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8; m.material.map = t; m.material.color.set(0xffffff); m.material.needsUpdate = true } t.image = cv; t.needsUpdate = true }
  return { scene, screens, setScreen, pin, tick, keep: new Set() }
}
// the LED wall: longitude and latitude to a spot on it
export const wallSpot = (lat, lon) => V(lon * .02606, 4.02 + lat * .0259, 0)
export async function buildStage(canvas, base, film) {
  const R = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: !!film }); R.toneMapping = THREE.AgXToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap
  const news = await studio(base, R, 'news', spot => { spot(763, [1, .85, .73], [-4, -5, 8], [.492, .615, -.615], 4, 2); spot(387, [.75, .84, 1], [4, -4, 5], [-.667, .667, -.333], 4, 1); spot(780, [.62, .79, 1], [.4, 2, 6.44], [-.1, -.5, -.86], 3, 1); spot(155, [.32, .49, 1], [-5, 1, 5], [.9, -.2, -.3], 3); spot(155, [.32, .49, 1], [5, 1, 5], [-.9, -.2, -.3], 3) })
  let traffic = null; const loadTraffic = async () => traffic ??= await studio(base, R, 'traffic', spot => { spot(890, [1, .85, .68], [-6, -5, 8], [.525, .657, -.541], 4, 2); spot(451, [.72, .85, 1], [1, -4, 5.7], [-.528, .704, -.475], 3.6, 1); spot(665, [.46, .79, 1], [-1.6, 2.1, 6.61], [-.238, -.609, -.757], 2.4, 1); spot(190, [.25, .56, 1], [-5, 1, 6], [.5, -.4, -.7], 2) })
  const cam = new THREE.PerspectiveCamera(30, 16 / 9, .5, 80), _p = V(), _t = V()
  const render = (shot, t, w, h) => { const c = CAMS[shot.cam] || CAMS.single, u = Math.min(1, Math.max(0, (t - shot.s) / Math.max(1, shot.e - shot.s))), e = /push|map|cams/.test(shot.cam) ? u * u * (3 - 2 * u) : u, st = shot.cam.startsWith('t_') ? traffic : news; if (!st) return
    _p.copy(c.p).lerp(c.p2, e); _t.copy(c.t).lerp(c.t2, e); _p.x += .012 * Math.sin(t * .61); _p.y += .01 * Math.sin(t * .83 + 1); cam.position.copy(_p); cam.lookAt(_t); cam.fov = c.fov; cam.aspect = w / h; cam.updateProjectionMatrix(); st.tick.value = t; R.setRenderTarget(null); R.render(st.scene, cam) }
  return { R, news, get traffic() { return traffic }, loadTraffic, render, cam }
}
