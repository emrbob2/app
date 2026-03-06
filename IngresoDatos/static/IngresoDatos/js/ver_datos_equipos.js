// ver_datos_equipos.js
// 1) Precarga mediciones por equipo+tipo_muestra
// 2) En EDITAR: crea N análisis SOLO 1 vez al cargar (según INIT_ANALISIS o deducido desde INIT)
// 3) En + / −: NO re-aplica init (para no pisar selecciones). Solo renombra names.
// 4) ✅ Al crear un bloque nuevo con "+": lo deja en BLANCO (no copia valores)
// 5) ✅ Antes de enviar el form: normaliza names (equipo_1, tipo_muestra_1, dato_*_1, ...)
// 6) ✅ keep_pairs: envía al backend las combinaciones (equipo,tipo_muestra) visibles para borrar de BD lo quitado.

(function () {
    // ✅ Si no estamos en la pantalla de ingreso, salir sin hacer nada
  if (!document.getElementById("msform")) return;
  if (!document.getElementById("analisis-container")) return;
  const INIT = window.__INIT_MEDICIONES__ || {};
  const INIT_ANALISIS = Array.isArray(window.__INIT_ANALISIS__) ? window.__INIT_ANALISIS__ : [];

  const VARS = [
    "alcalinidad_p","alcalinidad_m","alcalinidad_carbonatos","alcalinidad_bicarbonatos","alcalinidad_hidroxidos",
    "dureza_total","hierro","oxigeno_disuelto","sulfito","fosfato","posca_residual","solidos_suspendidos",
    "solidos_totales","conductividad","cloruros","ph","ciclos_concentracion","purga","silice","indice_langellier",
    "nitritos","turbidez","transporte_dureza","transporte_silice",
  ];

  function getCont() { return document.getElementById("analisis-container"); }
  function getBtnAdd() { return document.getElementById("btn-add-analisis"); }
  function getBtnDel() { return document.getElementById("btn-del-analisis"); }

  function getAnalisisItems() {
    const cont = getCont();
    if (!cont) return [];
    return Array.from(cont.querySelectorAll(".analisis-item"));
  }

  function getSelEquipo(item) {
    return (
      item.querySelector('[data-role="sel-equipo"]') ||
      item.querySelector('select[name^="equipo_"]') ||
      item.querySelector('select[name="equipo_global"]')
    );
  }

  function getSelMuestra(item) {
    return (
      item.querySelector('[data-role="sel-muestra"]') ||
      item.querySelector('select[name^="tipo_muestra_"]') ||
      item.querySelector('select[name="tipo_muestra_global"]')
    );
  }

  function getIdxFromItem(item, fallbackIdx) {
    const d = item?.dataset?.idx;
    if (d && /^\d+$/.test(d)) return d;
    return String(fallbackIdx);
  }

  function setInputValue(item, idx, varName, value) {
    const name = `dato_${varName}_${idx}`;
    const input = item.querySelector(`input[name="${name}"]`);
    if (!input) return;
    input.value = value == null ? "" : String(value);
  }

  function clearAllVars(item, idx) {
    VARS.forEach((v) => setInputValue(item, idx, v, ""));
  }

  // ✅ detectar si ya existen inputs "dato_*" (para no intentar precargar antes de tiempo)
  function hasAnyDatoInput(item, idx) {
    return !!item.querySelector(`input[name="dato_ph_${idx}"]`) || !!item.querySelector(`input[name^="dato_"]`);
  }

  function loadForItem(item, fallbackIdx, triesLeft = 25) {
    const idx = getIdxFromItem(item, fallbackIdx);

    // ✅ si todavía no se han creado los inputs, reintentar suave
    if (!hasAnyDatoInput(item, idx)) {
      if (triesLeft > 0) setTimeout(() => loadForItem(item, fallbackIdx, triesLeft - 1), 30);
      return;
    }

    // ✅ Si es bloque nuevo (creado con +) y aún no lo tocaron, SIEMPRE BLANCO
    if (item.dataset.new === "1") {
      clearAllVars(item, idx);
      return;
    }

    const selEq = getSelEquipo(item);
    const selTm = getSelMuestra(item);

    const eid = (selEq?.value || "").trim();
    const tm  = (selTm?.value || "").trim();

    if (!eid) {
      clearAllVars(item, idx);
      return;
    }

    const byEquipo  = INIT[String(eid)] || {};
    const byMuestra = byEquipo[String(tm || 0)] || byEquipo[String(0)] || {};

    clearAllVars(item, idx);
    VARS.forEach((v) => {
      if (Object.prototype.hasOwnProperty.call(byMuestra, v)) {
        setInputValue(item, idx, v, byMuestra[v]);
      }
    });
  }

  // ✅ Renombrar TODO por índice: selects + inputs dato_...
  function normalizeFieldNames() {
    const items = getAnalisisItems();

    items.forEach((item, i) => {
      const idx = String(i + 1);
      item.dataset.idx = idx;

      const badge = item.querySelector(".analisis-idx");
      if (badge) badge.textContent = idx;

      const selEq = getSelEquipo(item);
      const selTm = getSelMuestra(item);
      if (selEq) selEq.name = `equipo_${idx}`;
      if (selTm) selTm.name = `tipo_muestra_${idx}`;

      const inputs = Array.from(item.querySelectorAll('input[name^="dato_"]'));
      inputs.forEach((inp) => {
        inp.name = inp.name.replace(/_(\d+)$/, `_${idx}`);
      });
    });
  }

  // ✅ NUEVO: construir keep_pairs desde lo que está en pantalla
  function buildKeepPairs() {
    const input = document.getElementById("keepPairs");
    if (!input) return;

    const items = getAnalisisItems();
    const pairs = [];

    items.forEach((item) => {
      const selEq = getSelEquipo(item);
      const selTm = getSelMuestra(item);

      const eid = (selEq?.value || "").trim();
      if (!eid) return;

      const tm = (selTm?.value || "0").trim() || "0";

      pairs.push({
        equipo_id: String(eid),
        tipo_muestra_id: String(tm),
      });
    });

    input.value = JSON.stringify(pairs);
  }

  function bindChangeReload(item, fallbackIdx) {
    const selEq = getSelEquipo(item);
    const selTm = getSelMuestra(item);

    if (selEq && !selEq.dataset.boundReload) {
      selEq.dataset.boundReload = "1";
      selEq.addEventListener("change", () => {
        if (item.dataset.new === "1") item.dataset.new = "0";
        loadForItem(item, fallbackIdx);
        buildKeepPairs(); // ✅ mantener keep_pairs actualizado
      });
    }

    if (selTm && !selTm.dataset.boundReload) {
      selTm.dataset.boundReload = "1";
      selTm.addEventListener("change", () => {
        if (item.dataset.new === "1") item.dataset.new = "0";
        loadForItem(item, fallbackIdx);
        buildKeepPairs(); // ✅ mantener keep_pairs actualizado
      });
    }
  }

  function setSelectValue(selectEl, value) {
    if (!selectEl) return false;
    const v = String(value ?? "");
    if (!v) return false;

    const opt = Array.from(selectEl.options || []).find((o) => String(o.value) === v);
    if (!opt) return false;

    if (String(selectEl.value) === v) return true;
    selectEl.value = v;
    selectEl.dispatchEvent(new Event("change", { bubbles: true }));
    return true;
  }

  function deduceAnalisisFromINIT() {
    const out = [];
    const eids = Object.keys(INIT || {}).sort((a, b) => Number(a) - Number(b));

    eids.forEach((eid) => {
      const byEquipo = INIT[String(eid)] || {};
      const tmKeys = Object.keys(byEquipo)
        .filter((k) => /^\d+$/.test(k))
        .map((k) => String(parseInt(k, 10)))
        .filter((k) => k !== "NaN");

      const listTm = tmKeys.length ? tmKeys : ["0"];
      listTm.sort((a, b) => Number(a) - Number(b)).forEach((tm) => {
        out.push({ equipo_id: String(eid), tipo_muestra_id: String(tm) });
      });
    });

    const seen = new Set();
    return out.filter((x) => {
      const k = `${x.equipo_id}::${x.tipo_muestra_id}`;
      if (seen.has(k)) return false;
      seen.add(k);
      return true;
    });
  }

  function getDesiredList() {
    const fromServer = (INIT_ANALISIS || [])
      .map((x) => ({
        equipo_id: String(x.equipo_id ?? x.equipo ?? ""),
        tipo_muestra_id: String(x.tipo_muestra_id ?? x.tipo_muestra ?? "0"),
      }))
      .filter((x) => x.equipo_id);

    return fromServer.length ? fromServer : deduceAnalisisFromINIT();
  }

  // ====== CONTROL ======
  let initialApplied = false;
  let adjustingCount = false;

  function ensureAnalisisCount(targetCount) {
    const btnAdd = getBtnAdd();
    const btnDel = getBtnDel();
    if (!btnAdd || !btnDel) return;

    const safeTarget = Math.max(1, Number(targetCount || 1));
    let current = getAnalisisItems().length;

    adjustingCount = true;
    try {
      let guard = 0;

      while (current < safeTarget && guard < 200) {
        btnAdd.click();
        current = getAnalisisItems().length;
        guard++;
      }

      guard = 0;
      while (current > safeTarget && guard < 200) {
        btnDel.click();
        current = getAnalisisItems().length;
        guard++;
      }
    } finally {
      setTimeout(() => { adjustingCount = false; }, 0);
    }
  }

  function waitForAnalisisCount(target, triesLeft = 80) {
    return new Promise((resolve) => {
      (function tick() {
        const n = getAnalisisItems().length;
        if (n >= target || triesLeft <= 0) return resolve();
        triesLeft--;
        setTimeout(tick, 50);
      })();
    });
  }

  async function applyInitOnce() {
    if (initialApplied) return;

    const desired = getDesiredList();
    if (!desired.length) {
      initialApplied = true;
      return;
    }

    ensureAnalisisCount(desired.length);
    await waitForAnalisisCount(desired.length);

    normalizeFieldNames();

    const items = getAnalisisItems();
    desired.forEach((d, i) => {
      const item = items[i];
      if (!item) return;

      const fallbackIdx = i + 1;
      const selEq = getSelEquipo(item);
      const selTm = getSelMuestra(item);

      item.dataset.new = "0";
      item.dataset.booted = "1";

      setSelectValue(selEq, d.equipo_id);
      setSelectValue(selTm, d.tipo_muestra_id);

      bindChangeReload(item, fallbackIdx);
      loadForItem(item, fallbackIdx);
    });

    initialApplied = true;

    // ✅ importante: al terminar init, ya tenemos la lista visible
    buildKeepPairs();
  }

  function refreshAfterChange() {
    normalizeFieldNames();

    const items = getAnalisisItems();
    items.forEach((item, i) => {
      const fallbackIdx = i + 1;
      bindChangeReload(item, fallbackIdx);

      if (initialApplied && !item.dataset.booted) {
        item.dataset.booted = "1";
        item.dataset.new = "1";
        clearAllVars(item, getIdxFromItem(item, fallbackIdx));
        return;
      }
    });

    // ✅ siempre mantener keep_pairs coherente con lo que ves
    buildKeepPairs();
  }

  function waitCloneReadyAndStart(triesLeft = 120) {
    const cont = getCont();
    const btnAdd = getBtnAdd();
    const itemsLen = getAnalisisItems().length;

    if (cont && btnAdd && itemsLen === 0) {
      btnAdd.click();
    }

    const hasFirstItem = getAnalisisItems().length > 0;

    if (cont && btnAdd && hasFirstItem) {
      applyInitOnce().then(() => refreshAfterChange());
      return;
    }
    if (triesLeft <= 0) {
      applyInitOnce().then(() => refreshAfterChange());
      return;
    }
    setTimeout(() => waitCloneReadyAndStart(triesLeft - 1), 50);
  }

  document.addEventListener("DOMContentLoaded", () => {
    waitCloneReadyAndStart();

    const form = document.getElementById("msform");
    if (form && !form.dataset.boundNormalize) {
      form.dataset.boundNormalize = "1";
      form.addEventListener("submit", () => {
        // ✅ garantiza nombres correctos al enviar
        normalizeFieldNames();

        // ✅ y manda keep_pairs correcto al backend
        buildKeepPairs();
      });
    }
  });

  document.addEventListener("analisis:changed", () => {
    if (adjustingCount) return;
    refreshAfterChange();
  });
})();