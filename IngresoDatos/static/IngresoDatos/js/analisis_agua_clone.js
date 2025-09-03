// Clonado de “Análisis de Agua” (agregar/eliminar y reindexar)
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
    alcalinidad_hidroxidos: "Alcalinidad por HIDRÓXIDOS (ppm de CaCO3)",
    dureza_total: "DUREZA TOTAL (ppm CaCO3)",
    hierro: "HIERRO (ppm Fe)",
    oxigeno_disuelto: "OXÍGENO DISUELTO (ppm CO₂)",
    sulfito: "SULFITO (ppm)",
    fosfato: "FOSFATO (ppm)",
    posca_residual: "POSCA RESIDUAL (ppm)",
    solidos_suspendidos: "SÓLIDOS SUSPENDIDOS (ppm)",
    solidos_totales: "SÓLIDOS TOTALES (ppm)",
    conductividad: "CONDUCTIVIDAD (µS/cm)",
    cloruros: "CLORUROS (ppm)",
    ph: "pH",
    ciclos_concentracion: "CICLOS DE CONCENTRACIÓN",
    purga: "PURGA (L / %)",
    silice: "SÍLICE (ppm)",
    indice_langellier: "ÍNDICE LANGELLIER",
    nitritos: "NITRITOS (ppm)",
    turbidez: "TURBIDEZ (NTU)",
    transporte_dureza: "TRANSPORTE DUREZA",
    transporte_silice: "TRANSPORTE SÍLICE",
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

      // Reindexa selects (marcados con .js-indexed)
      item.querySelectorAll('.js-indexed[name]').forEach(ctrl => {
        ctrl.name = ctrl.name.replace(/_(\d+)$/, `_${idx}`);
      });
    });
  }

  // Agrega un análisis
  function addAnalisis(){
    const wrap = document.createElement('div');
    wrap.innerHTML = tpl.innerHTML.trim();
    const item = wrap.firstElementChild;

    const nextIdx = cont.querySelectorAll('.analisis-item').length + 1;
    item.dataset.idx = String(nextIdx);
    item.querySelector('.analisis-idx').textContent = nextIdx;

    // Pinta filas
    const tbody = item.querySelector('tbody');
    tbody.innerHTML = rowsHtml(nextIdx);

    // Nombres de los 2 selects
    const selTipoEq = item.querySelector('select[name^="tipo_equipo_"]');
    const selTM     = item.querySelector('select[name^="tipo_muestra_"]');
    if (selTipoEq) selTipoEq.name = `tipo_equipo_${nextIdx}`;
    if (selTM)     selTM.name     = `tipo_muestra_${nextIdx}`;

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
