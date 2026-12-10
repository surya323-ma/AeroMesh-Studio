const $ = s => document.querySelector(s);
const form = $('#upload-form'), drop = $('#drop'), input = $('#video'), submit = $('#submit');
const msg = $('#form-msg'), bar = $('#bar'), prev = $('#preview');
let file = null;

function showMsg(t, ok) { msg.textContent = t; msg.hidden = !t; msg.className = 'msg' + (ok ? ' ok' : ''); }
function pick(f) {
  if (!f) return;
  file = f; drop.classList.add('has');
  $('#drop-title').textContent = f.name;
  $('#drop-sub').textContent = `${(f.size / 2 ** 20).toFixed(1)} MB`;
  if (!$('#name').value) $('#name').value = f.name.replace(/\.[^.]+$/, '');
  prev.src = URL.createObjectURL(f); prev.hidden = false; submit.disabled = false; showMsg('');
}
input.addEventListener('change', () => pick(input.files[0]));
drop.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); input.click(); } });
['dragenter', 'dragover'].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add('over'); }));
['dragleave', 'drop'].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove('over'); }));
drop.addEventListener('drop', e => pick(e.dataTransfer.files[0]));

form.addEventListener('submit', e => {
  e.preventDefault(); if (!file) return;
  const fd = new FormData(form); fd.set('video', file); fd.set('render', $('#render').checked ? '1' : '0');
  const xhr = new XMLHttpRequest(); xhr.open('POST', '/api/jobs');
  submit.disabled = true; bar.hidden = false; showMsg('');
  xhr.upload.onprogress = ev => { if (ev.lengthComputable) bar.firstElementChild.style.width = (ev.loaded / ev.total * 100) + '%'; };
  xhr.onload = () => {
    let r = {}; try { r = JSON.parse(xhr.responseText); } catch { }
    if (xhr.status === 201) { location.href = '/jobs/' + r.id; return; }
    showMsg(r.error || `Upload failed (${xhr.status}).`); submit.disabled = false; bar.hidden = true;
  };
  xhr.onerror = () => { showMsg('Network error during upload.'); submit.disabled = false; bar.hidden = true; };
  xhr.send(fd);
});

const list = $('#job-list');
async function load() {
  try {
    const { jobs } = await (await fetch('/api/jobs')).json();
    list.innerHTML = '';
    for (const j of jobs) {
      const li = document.createElement('li');
      const pct = Math.round(j.progress * 100);
      li.innerHTML = `<div><a class="name" href="/jobs/${j.id}"></a><div class="meta"></div></div>
        <div style="display:flex;gap:12px;align-items:center"><div class="bar mini" ${j.state === 'running' ? '' : 'hidden'}><i style="width:${pct}%"></i></div><span class="badge ${j.state}">${j.state}</span></div>`;
      li.querySelector('.name').textContent = j.name;
      li.querySelector('.meta').textContent = j.demo ? 'Built-in sample model' : `${ago(j.created)}${j.video ? ` · ${j.video.seconds}s · ${j.video.w}×${j.video.h}` : ''}`;
      list.append(li);
    }
    if (jobs.some(j => j.state === 'running' || j.state === 'queued')) setTimeout(load, 4000);
  } catch { list.innerHTML = '<li class="muted">Could not load projects.</li>'; }
}
$('#refresh').onclick = load; load();
