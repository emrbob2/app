// ====== Observaciones (comentarios con autor y fecha) ======
(function () {
  document.addEventListener('DOMContentLoaded', function () {
    const obsRoot   = document.getElementById('observaciones');
    const obsForm   = document.getElementById('obsForm');
    const obsText   = document.getElementById('obsText');
    const obsList   = document.getElementById('obsList');
    const obsCount  = document.getElementById('obsCount');

    // Si esta página no tiene el bloque, salimos en silencio
    if (!obsRoot || !obsForm || !obsText || !obsList) return;

    // Usuario actual (desde data-attribute o fallback)
    const CURRENT_USER =
      obsRoot.dataset.username && obsRoot.dataset.username.trim()
        ? obsRoot.dataset.username.trim()
        : 'Usuario';

    // (Opcional) Si quieres alinear la fecha al reloj de servidor que ya tienes en el DOM:
    const serverClock = document.getElementById('server-clock');
    const serverEpoch = serverClock?.dataset?.epoch ? Number(serverClock.dataset.epoch) * 1000 : null;

    // Clave de storage (puedes hacerlo por cliente si tienes ID en el template)
    const STORAGE_KEY = 'observaciones'; // e.g., `observaciones:cliente:${cliente.id}`

    const loadObs = () => {
      try {
        const raw = localStorage.getItem(STORAGE_KEY);
        return raw ? JSON.parse(raw) : [];
      } catch (e) {
        console.warn('Observaciones corruptas. Reinicio.', e);
        localStorage.removeItem(STORAGE_KEY);
        return [];
      }
    };

    const saveObs = (items) => {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
      updateCount(items.length);
    };

    const updateCount = (n) => {
      if (obsCount) obsCount.textContent = String(n || 0);
    };

    const fmtDate = (iso) => {
      const d = new Date(iso);
      // Muestra legible en es-EC
      try {
        return d.toLocaleString('es-EC', {
          year: 'numeric', month: '2-digit', day: '2-digit',
          hour: '2-digit', minute: '2-digit', second: '2-digit'
        });
      } catch {
        return d.toISOString();
      }
    };

    const sanitize = (s) => String(s || '').replace(/[<>&]/g, c => ({'<':'&lt;','>':'&gt;','&':'&amp;'}[c]));

    const renderObs = () => {
      const items = loadObs();
      obsList.innerHTML = '';
      updateCount(items.length);

      if (!items.length) {
        obsList.innerHTML = `<div class="text-muted fst-italic">Sin observaciones aún.</div>`;
        return;
      }

      for (const it of items) {
        const wrapper = document.createElement('div');
        wrapper.className = 'card border-0 border-start border-3 mb-2';
        wrapper.style.borderLeftColor = '#0d6efd';
        wrapper.dataset.id = it.id;

        wrapper.innerHTML = `
          <div class="card-body py-2">
            <div class="d-flex justify-content-between align-items-start">
              <div class="me-3">
                <div class="fw-semibold">${sanitize(it.author)}</div>
                <div class="text-muted small">${fmtDate(it.createdAt)}</div>
              </div>
              <button type="button" class="btn btn-sm btn-link text-danger p-0 btn-del-obs" aria-label="Eliminar">Eliminar</button>
            </div>
            <div class="mt-2">${sanitize(it.text).replace(/\n/g, '<br>')}</div>
          </div>
        `;
        obsList.appendChild(wrapper);
      }
    };

    // Añadir observación
    obsForm.addEventListener('submit', function (e) {
      e.preventDefault();
      const text = obsText.value.trim();
      if (!text) {
        obsText.focus();
        return;
      }

      // Fecha preferiblemente desde server epoch si lo deseas (sincronía aproximada)
      const now = serverEpoch ? new Date(serverEpoch + (Date.now() - performance.timing.navigationStart)) : new Date();

      const items = loadObs();
      items.unshift({
        id: (crypto?.randomUUID?.() || (Date.now() + Math.random().toString(16).slice(2))),
        text,
        author: CURRENT_USER,
        createdAt: now.toISOString()
      });
      saveObs(items);
      obsForm.reset();
      renderObs();
      obsText.focus();
    });

    // Borrado por delegación
    obsList.addEventListener('click', function (e) {
      const btn = e.target.closest('.btn-del-obs');
      if (!btn) return;
      const card = btn.closest('[data-id]');
      const id = card?.dataset?.id;
      if (!id) return;

      const items = loadObs();
      const idx = items.findIndex(x => x.id === id);
      if (idx >= 0) {
        items.splice(idx, 1);
        saveObs(items);
        renderObs();
      }
    });

    // Primera render
    renderObs();
  });
})();
