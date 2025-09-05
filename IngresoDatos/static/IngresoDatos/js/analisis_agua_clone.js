// Clonado de “Análisis de Agua” (agregar/eliminar y reindexar) + IDs/labels accesibles
(function(){
  const cont   = document.getElementById('analisis-container');
  const tpl    = document.getElementById('tpl-analisis');
  const btnAdd = document.getElementById('btn-add-analisis');
  if (!cont || !tpl || !btnAdd) return;

  // === Catálogo de variables (columna "Datos" de una sola caja) ===
    const LABELS = {
      alcalinidad_p: "Alcalinidad P, FENOFTALEINA (ppm de CaCO3)",
      alcalinidad_m: "Alcalinidad M, TOTAL (ppm de CaCO3)",
      alcalinidad_carbonatos: "Alcalinidad por CARBONATOS (ppm de CaCO3)",
      alcalinidad_bicarbonatos: "Alcalinidad por BICARBONATOS (ppm de CaCO3)",
      alcalinidad_hidroxidos: "Alcalinidad por HIDROXIDOS (ppm de CaCO3)",
      dureza_total: "DUREZA TOTAL (ppm CaCO3)",
      hierro: "HIERRO (ppm Fe)",
      oxigeno_disuelto: "OXÍGENO DISUELTO (ppm CO₂)",
      sulfito: "SULFITO (ppm S03)",
      fosfato: "FOSFATO (ppm PO4)",
      posca_residual: "POSCA RESIDUAL (ppm)",
      solidos_suspendidos: "SÓLIDOS SUSPENDIDOS (ppm)",
      solidos_totales: "SÓLIDOS TOTALES (ppm)",
      conductividad: "CONDUCTIVIDAD (microomhs)",
      cloruros: "CLORUROS (ppm Cl)",
      ph: "pH",
      ciclos_concentracion: "CICLOS DE CONCENTRACIÓN",
      purga: "% PURGA",
      silice: "SÍLICE ppm S02",
      indice_langellier: "ÍNDICE LANGELLIER",
      nitritos: "NITRITOS",
      turbidez: "TURBIDEZ",
      transporte_dureza: "% TRANSPORTE DUREZA",
      transporte_silice: "% TRANSPORTE SÍLICE",
    };
  const VARS = Object.keys(LABELS);

  // Crea el cuerpo de filas (una sola celda de entrada por variable)
  function rowsHtml(idx){
    return VARS.map(v => `
      <tr>
        <td>${LABELS[v]}</td>
        <td>
          <input type="text" class="form-control" name="dato_${v}_${idx}" placeholder="Ingrese valor">
        </td>
      </tr>
    `).join('');
  }

  // === Helpers para asociar label <-> select
  function findLabelForSelect(selectEl) {
    if (!selectEl) return null;
    // 1) Si el select está envuelto por <label>...</label>
    const wrap = selectEl.closest('label');
    if (wrap) return wrap;
    // 2) Si el label es el hermano anterior
    const prev = selectEl.previousElementSibling;
    if (prev && prev.tagName === 'LABEL') return prev;
    // 3) Buscar dentro del mismo "col" el primer label
    const col = selectEl.closest('.col-12, .col-md-6, .col');
    if (col) {
      const lbl = col.querySelector('label');
      if (lbl) return lbl;
    }
    return null;
  }

  function setIdAndFor(selectEl, baseId) {
    if (!selectEl) return;
    // Si ya tiene id correcto, no tocar
    if (!selectEl.id || !selectEl.id.startsWith(baseId)) {
      selectEl.id = baseId;
    }
    const lbl = findLabelForSelect(selectEl);
    if (lbl && lbl.tagName === 'LABEL' && lbl.htmlFor !== selectEl.id) {
      lbl.setAttribute('for', selectEl.id);
    }
  }

  // Reindexa TODOS los controles de un análisis
  function reindexAll(){
    const items = cont.querySelectorAll('.analisis-item');
    items.forEach((item, i) => {
      const idx = i + 1;
      item.dataset.idx = String(idx);

      // Badge #
      const badge = item.querySelector('.analisis-idx');
      if (badge) badge.textContent = idx;

      // Reindexa inputs de la tabla
      item.querySelectorAll('tbody input[name]').forEach(inp => {
        inp.name = inp.name.replace(/_(\d+)$/, `_${idx}`);
      });

      // Reindexa selects de tipo_equipo y tipo_muestra (por name)
      const selTipoEq = item.querySelector('select[name^="tipo_equipo_"], select[name="tipo_equipo_global"]');
      const selTM     = item.querySelector('select[name^="tipo_muestra_"], select[name="tipo_muestra_global"]');

      if (selTipoEq) {
        selTipoEq.name = `tipo_equipo_${idx}`;
        setIdAndFor(selTipoEq, `tipo_equipo_${idx}`);
      }
      if (selTM) {
        selTM.name = `tipo_muestra_${idx}`;
        setIdAndFor(selTM, `tipo_muestra_${idx}`);
      }
    });
  }

  // Agrega un análisis
  function addAnalisis(){
    const wrap = document.createElement('div');
    // Importante: usar content.cloneNode si tu template es <template>; aquí mantenemos tu innerHTML actual
    wrap.innerHTML = tpl.innerHTML.trim();
    const item = wrap.firstElementChild;

    const nextIdx = cont.querySelectorAll('.analisis-item').length + 1;
    item.dataset.idx = String(nextIdx);
    const badge = item.querySelector('.analisis-idx');
    if (badge) badge.textContent = nextIdx;

    // Pinta filas
    const tbody = item.querySelector('tbody');
    if (tbody) tbody.innerHTML = rowsHtml(nextIdx);

    // Nombres + IDs + labels de los 2 selects (robusto con varios templates)
    const selTipoEq = item.querySelector('select[name^="tipo_equipo_"], select[name="tipo_equipo_global"]');
    const selTM     = item.querySelector('select[name^="tipo_muestra_"], select[name="tipo_muestra_global"]');

    if (selTipoEq) {
      selTipoEq.name = `tipo_equipo_${nextIdx}`;
      setIdAndFor(selTipoEq, `tipo_equipo_${nextIdx}`);
    }
    if (selTM) {
      selTM.name = `tipo_muestra_${nextIdx}`;
      setIdAndFor(selTM, `tipo_muestra_${nextIdx}`);
    }

    // Eliminar
    const btnDel = item.querySelector('.btn-del-analisis');
    if (btnDel) {
      btnDel.addEventListener('click', () => {
        item.remove();
        reindexAll();
      });
    }

    cont.appendChild(item);
  }

  // Wire
  btnAdd.addEventListener('click', addAnalisis);

  // Primer análisis por defecto
  addAnalisis();
})();
