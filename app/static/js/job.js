import { Viewer } from './viewer.js';
const $ = s => document.querySelector(s);
const root = $('.viewer-layout'), jid = root.dataset.job, demo = root.dataset.demo === '1';
const DL = { mesh: 'Textured mesh (.ply)', dense: 'Dense point cloud (.ply)', sparse: 'Sparse point cloud (.ply)', cameras: 'Camera poses (.json)',
  video_main: 'Full walkthrough video (.mp4)', video_sparse: 'Sparse cloud video (.mp4)', video_dense: 'Dense reconstruction video (.mp4)' };
let viewer = null, wanted = {}, loading = new Set(), timer = null;

function initViewer() {
  try { viewer = new Viewer($('#viewer')); } catch (e) { $('#v-empty').innerHTML = '<p>WebGL is not available in this browser. You can still download the files.</p>'; }
}
async function ensureLayer(kind) {
  if (!viewer || viewer.has(kind) || loading.has(kind)) return;
  loading.add(kind); $('#v-load').hidden = false;
  try {
    await viewer.load(kind, `/files/${jid}/${kind}`);
    const cb = document.querySelector(`[data-layer="${kind}"]`); cb.disabled = false;
    if (kind in wanted ? wanted[kind] : defaultOn(kind)) { cb.checked = true; viewer.show(kind, true); }
    $('#v-empty').hidden = true;
  } catch (e) { toast(`Could not load ${kind}`); }
  loading.delete(kind); $('#v-load').hidden = loading.size === 0;
}
function defaultOn(k) {
  const have = k2 => viewer.has(k2) || document.querySelector(`[data-layer="${k2}"]`)?.checked;
  if (k === 'mesh') return true;
  if (k === 'dense') return !have('mesh');
  if (k === 'sparse') return !have('mesh') && !have('dense');
  return false;
}
document.querySelectorAll('[data-layer]').forEach(cb => cb.addEventListener('change', () => { wanted[cb.dataset.layer] = cb.checked; viewer?.show(cb.dataset.layer, cb.checked); }));
$('#psize').oninput = e => viewer?.setPointSize(+e.target.value);
$('#v-reset').onclick = () => viewer?.reset();
$('#v-shot').onclick = () => viewer?.screenshot(`${jid}.png`);
$('#v-rotate').onclick = e => { const on = e.target.getAttribute('aria-pressed') !== 'true'; e.target.setAttribute('aria-pressed', on); e.target.textContent = on ? 'Stop rotating' : 'Auto-rotate'; viewer?.autoRotate(on); };
$('#cancel').onclick = async () => { if (confirm('Cancel this reconstruction?')) { await fetch(`/api/jobs/${jid}/cancel`, { method: 'POST' }); poll(); } };

function render(j) {
  $('#state').textContent = j.state; $('#state').className = 'badge ' + j.state;
  const pct = Math.round(j.progress * 100); $('#pct').textContent = pct + '%'; $('#pbar').style.width = pct + '%';
  $('#cancel').hidden = !['queued', 'running'].includes(j.state);
  const err = $('#err'); err.hidden = !j.error; err.textContent = j.error || '';
  $('#stepper').innerHTML = j.stages.map((s, i) => `<li class="${s.state}"><span class="dot">${s.state === 'done' ? '✓' : s.state === 'failed' ? '!' : s.state === 'running' ? '' : i + 1}</span>
    <div><b>${s.title}</b><small>${s.desc}</small></div><time>${s.secs != null ? fmtTime(s.secs) : ''}</time></li>`).join('');
  if (demo) { $('#stepper').innerHTML = '<li class="done"><span class="dot">✓</span><div><b>Pre-computed sample</b><small>A reconstruction from a real 4K drone clip, bundled with the app.</small></div><time></time></li>'; }
  const dl = j.available.filter(k => DL[k]);
  $('#dl-card').hidden = !dl.length;
  $('#downloads').innerHTML = dl.map(k => `<li><a href="/files/${jid}/${k}?dl=1" download><b>${DL[k]}</b><span>Download</span></a></li>`).join('');
  if (j.log) { const pre = $('#log'), stick = pre.scrollTop + pre.clientHeight >= pre.scrollHeight - 30; pre.textContent = j.log.join('\n'); if (stick) pre.scrollTop = pre.scrollHeight; }
  ['mesh', 'dense', 'sparse', 'cameras'].forEach(k => j.available.includes(k) && ensureLayer(k));
  if (['queued', 'running'].includes(j.state)) $('#v-empty p').textContent = j.state === 'queued' ? 'Waiting for the worker…' : 'Reconstructing… layers appear as each stage finishes.';
  else if (!j.available.length) { $('#v-empty .spinner').hidden = true; $('#v-empty p').textContent = 'No model was produced for this project.'; }
}
async function poll() {
  clearTimeout(timer);
  try {
    const r = await fetch(`/api/jobs/${jid}`); if (!r.ok) throw 0; const j = await r.json(); render(j);
    if (['queued', 'running'].includes(j.state)) timer = setTimeout(poll, 2500);
  } catch { timer = setTimeout(poll, 6000); }
}
initViewer(); poll();
