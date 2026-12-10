import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { PLYLoader } from 'three/addons/loaders/PLYLoader.js';

export class Viewer {
  constructor(el) {
    this.el = el;
    this.renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    el.append(this.renderer.domElement);
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(50, 1, 0.01, 5000);
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.scene.add(new THREE.HemisphereLight(0xffffff, 0x334455, 1.6));
    const sun = new THREE.DirectionalLight(0xffffff, 1.4); sun.position.set(3, 6, 4); this.scene.add(sun);
    // SfM world frame has +Y pointing down (OpenCV); flip so the building stands upright.
    this.group = new THREE.Group(); this.group.rotation.x = Math.PI; this.scene.add(this.group);
    this.layers = {}; this.pointSize = 2; this.fitted = false;
    new ResizeObserver(() => this.resize()).observe(el); this.resize();
    this.renderer.setAnimationLoop(() => { this.controls.update(); this.renderer.render(this.scene, this.camera); });
  }
  resize() {
    const w = this.el.clientWidth, h = this.el.clientHeight; if (!w || !h) return;
    this.renderer.setSize(w, h, false); this.camera.aspect = w / h; this.camera.updateProjectionMatrix();
  }
  has(k) { return !!this.layers[k]; }
  show(k, on) { if (this.layers[k]) this.layers[k].visible = on; }
  async load(kind, url) {
    if (this.layers[kind]) return;
    let obj;
    if (kind === 'cameras') {
      const j = await (await fetch(url)).json();
      const pts = j.cameras.map(c => new THREE.Vector3(...c.centre));
      obj = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts),
        new THREE.LineDashedMaterial({ color: 0xf59e0b, dashSize: 0.3, gapSize: 0.15 }));
      obj.computeLineDistances();
    } else {
      const geo = await new PLYLoader().loadAsync(url);
      if (kind === 'mesh') {
        geo.computeVertexNormals();
        obj = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.9, metalness: 0 }));
      } else {
        obj = new THREE.Points(geo, new THREE.PointsMaterial({ size: this.pointSize * 0.02, vertexColors: true, sizeAttenuation: true }));
        obj.userData.points = true;
      }
    }
    obj.visible = false; this.layers[kind] = obj; this.group.add(obj);
    if (!this.fitted && kind !== 'cameras') this.fit(obj);
  }
  fit(obj) {
    obj.visible = true; this.group.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(obj), c = box.getCenter(new THREE.Vector3()), s = box.getSize(new THREE.Vector3());
    const d = Math.max(s.x, s.y, s.z) || 1; this.diag = d;
    this.home = { pos: c.clone().add(new THREE.Vector3(d * 0.2, d * 0.35, d * 1.0)), target: c };
    this.camera.near = d / 500; this.camera.far = d * 50; this.camera.updateProjectionMatrix();
    this.setPointSize(this.pointSize); this.reset(); this.fitted = true; obj.visible = false;
  }
  setPointSize(v) {
    this.pointSize = v;
    for (const o of Object.values(this.layers)) if (o.userData.points) o.material.size = v * (this.diag || 10) * 0.004;
  }
  reset() { if (!this.home) return; this.camera.position.copy(this.home.pos); this.controls.target.copy(this.home.target); this.controls.update(); }
  autoRotate(on) { this.controls.autoRotate = on; this.controls.autoRotateSpeed = 1.2; }
  screenshot(name) {
    this.renderer.render(this.scene, this.camera);
    const a = document.createElement('a'); a.href = this.renderer.domElement.toDataURL('image/png'); a.download = name; a.click();
  }
}
