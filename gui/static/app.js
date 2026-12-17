// Library Management System - small interactions (no libraries needed)

// Toasts: flash messages slide in and leave by themselves
document.querySelectorAll('.toast').forEach((t, i) => {
  setTimeout(() => { t.classList.add('hide'); setTimeout(() => t.remove(), 320); }, 4200 + i * 600);
  t.addEventListener('click', () => t.remove());
});

// Ask before actions that cannot be undone easily
document.addEventListener('submit', e => {
  const btn = e.submitter;
  const msg = btn && btn.dataset.confirm;
  if (msg && !confirm(msg)) e.preventDefault();
});

// Ledger numbers count up when the dashboard opens
document.querySelectorAll('[data-count]').forEach(el => {
  const end = parseFloat(el.dataset.count) || 0;
  if (!end) { el.textContent = '0'; return; }
  const t0 = performance.now(), dur = 700;
  const step = now => {
    const p = Math.min(1, (now - t0) / dur), v = end * (1 - Math.pow(1 - p, 3));
    el.textContent = Number.isInteger(end) ? Math.round(v) : v.toFixed(1);
    if (p < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
});

// Keyboard shortcuts for the librarian (only when not typing in a field)
const keys = { b: '/borrow', r: '/return', m: '/members', k: '/books', f: '/fines', d: '/dashboard', o: '/reports' };
document.addEventListener('keydown', e => {
  const tag = (e.target.tagName || '').toLowerCase();
  if (['input', 'textarea', 'select'].includes(tag) || e.ctrlKey || e.metaKey || e.altKey) return;
  if (!document.body.dataset.staff) return;
  const go = keys[e.key.toLowerCase()];
  if (go) { e.preventDefault(); location.href = go; }
});

// Scanner-friendly: pressing Enter in the first ID field jumps to the next field
document.querySelectorAll('[data-next]').forEach(inp => {
  inp.addEventListener('keydown', e => {
    if (e.key === 'Enter') {
      const nxt = document.getElementById(inp.dataset.next);
      if (nxt && !nxt.value) { e.preventDefault(); nxt.focus(); }
    }
  });
});

// Fines page: live total of the selected fines
const fineBoxes = document.querySelectorAll('input[name=fineId]');
if (fineBoxes.length) {
  const out = document.getElementById('selTotal'), btn = document.getElementById('payBtn');
  const upd = () => {
    let s = 0, n = 0;
    fineBoxes.forEach(b => { if (b.checked) { s += parseFloat(b.dataset.amount); n++; } });
    out.textContent = s % 1 ? s.toFixed(2) : s;
    btn.disabled = n === 0;
  };
  fineBoxes.forEach(b => b.addEventListener('change', upd));
  upd();
}

// ---------------- UC1: live catalog search on the terminal ----------------
const q = document.getElementById('q');
if (q) {
  const box = document.getElementById('results'), count = document.getElementById('count');
  let type = 'title', timer = null, last = '';
  const colors = { available: '#2f6b4f', 'on loan': '#2b4c7e', lost: '#a8322a' };
  const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const render = (list, text) => {
    count.textContent = text.length < 2 ? '' : `${list.length} found`;
    if (text.length < 2) { box.innerHTML = ''; return; }
    if (!list.length) { box.innerHTML = `<div class="empty">Nothing under that ${type}. Try fewer words, or ask the librarian at the desk.</div>`; return; }
    box.innerHTML = list.map((b, i) => `
      <div class="bookcard" style="--bk:${colors[b.status] || '#b28a4c'}; animation-delay:${Math.min(i, 12) * 30}ms">
        <div class="call"><span>No. ${String(b.id).padStart(4, '0')}</span><span class="st ${b.status.replace(' ', '-')}">${b.status}</span></div>
        <div class="bt">${esc(b.title)}</div>
        <div class="ba">${esc(b.author)}</div>
        <div class="bs">${esc(b.subject)}</div>
      </div>`).join('');
  };
  const run = () => {
    const text = q.value.trim();
    const key = type + '|' + text;
    if (key === last) return;
    last = key;
    if (text.length < 2) return render([], text);
    fetch(`/api/search?type=${type}&q=${encodeURIComponent(text)}`).then(r => r.json()).then(list => render(list, text));
  };
  q.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(run, 180); });
  document.querySelectorAll('.seg button').forEach(btn => btn.addEventListener('click', () => {
    document.querySelectorAll('.seg button').forEach(x => x.classList.remove('on'));
    btn.classList.add('on'); type = btn.dataset.type;
    q.placeholder = { title: 'Type a book title...', author: 'Type an author name...', subject: 'Type a subject...' }[type];
    last = ''; run(); q.focus();
  }));
  document.querySelectorAll('.chip').forEach(c => c.addEventListener('click', () => {
    document.querySelector('.seg button[data-type=subject]').click();
    q.value = c.dataset.q; last = ''; run();
  }));
  document.addEventListener('keydown', e => { if (e.key === '/' && document.activeElement !== q) { e.preventDefault(); q.focus(); } });
}
