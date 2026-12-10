window.toast = (msg, ms = 3500) => {
  const t = document.createElement('div'); t.className = 'toast'; t.textContent = msg;
  document.getElementById('toasts').append(t); setTimeout(() => t.remove(), ms);
};
window.fmtTime = s => s == null ? '' : s < 60 ? `${Math.round(s)}s` : `${Math.floor(s / 60)}m ${Math.round(s % 60)}s`;
window.ago = ts => { if (!ts) return ''; const d = (Date.now() / 1000 - ts); return d < 60 ? 'just now' : d < 3600 ? `${Math.floor(d / 60)} min ago` : d < 86400 ? `${Math.floor(d / 3600)} h ago` : `${Math.floor(d / 86400)} d ago`; };
