// Render del acordeón de equipos (usa equipos_payload|json_script en el template)
(function () {
  const wrapper = document.getElementById('equipos-wrapper');
  const dataEl  = document.getElementById('equipos-json');
  if (!wrapper || !dataEl) return;

  function two(n){ return String(n).padStart(2,'0'); }
  function fmtDate(iso){
    if (!iso) return '—';
    const d = new Date(iso);
    if (isNaN(d)) return '—';
    const M  = two(d.getMonth()+1);
    const D  = two(d.getDate());
    const Y  = d.getFullYear();
    let  h   = d.getHours();
    const tt = h >= 12 ? 'PM' : 'AM';
    h = h % 12; if (h === 0) h = 12;
    return `${M}/${D}/${Y} ${two(h)}:${two(d.getMinutes())}:${two(d.getSeconds())} ${tt}`;
  }

  const equipos = JSON.parse(dataEl.textContent || '[]');
  if (!equipos.length) {
    wrapper.innerHTML = '<div class="alert alert-warning mb-0">Este cliente aún no tiene equipos registrados.</div>';
    return;
  }

  const accId = 'acc-equipos';
  const parts = [];
  parts.push(`<div class="accordion" id="${accId}">`);

  equipos.forEach((eq, idx) => {
    const itemId     = `eq-${eq.equipo_id || idx}`;
    const headingId  = `hd-${itemId}`;
    const collapseId = `col-${itemId}`;
    const creadoTxt  = fmtDate(eq.fecha_creacion);
    const actTxt     = fmtDate(eq.fecha_actualizacion);
    const pretty     = JSON.stringify(eq, null, 2);

    parts.push(`
      <div class="accordion-item">
        <h2 class="accordion-header" id="${headingId}">
          <button class="accordion-button collapsed"
                  type="button"
                  data-bs-toggle="collapse"
                  data-bs-target="#${collapseId}"
                  aria-expanded="false"
                  aria-controls="${collapseId}">
            <div class="d-flex flex-column">
              <span class="fw-semibold">${eq.tipo_equipo || '—'}</span>
              <small class="text-muted">
                ${eq.equipo_nombre || ('Equipo ' + (eq.equipo_id ?? ''))}
                · Creado: ${creadoTxt}
                · Actualizado: ${actTxt}
              </small>
            </div>
          </button>
        </h2>
        <div id="${collapseId}"
             class="accordion-collapse collapse"
             aria-labelledby="${headingId}"
             data-bs-parent="#${accId}">
          <div class="accordion-body">
            <pre class="bg-light p-3 rounded border mb-0" style="max-height:420px;overflow:auto;"><code>${pretty}</code></pre>
          </div>
        </div>
      </div>
    `);
  });

  parts.push(`</div>`);
  wrapper.innerHTML = parts.join('\n');
})();

// Red de seguridad por si algo quedara abierto
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.accordion-collapse.show')
    .forEach(el => el.classList.remove('show'));

  document.querySelectorAll('.accordion-button[aria-expanded="true"]')
    .forEach(btn => {
      btn.classList.add('collapsed');
      btn.setAttribute('aria-expanded', 'false');
    });
});
