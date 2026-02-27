// static/Reportes/js/reporte_charts.js
(function () {
  // -----------------------------
  // Utils
  // -----------------------------
  function $(sel, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(sel));
  }

  // Lee <script type="application/json" id="{chartId}-data">...</script>
  function readSeriesFromScript(containerEl) {
    var tag = document.getElementById(containerEl.id + '-data');
    if (!tag || tag.tagName !== 'SCRIPT') return [];
    try { return JSON.parse(tag.textContent || '[]'); } catch (e) { return []; }
  }

  // Acepta "YYYY-MM-DD" o "YYYY-MM-DD HH:mm" (sin zona). Si viene Date/ts, formatea en local.
  function toLocalDateStr(x) {
    if (!x) return null;
    if (typeof x === 'string') {
      // Plotly acepta "YYYY-MM-DD" y "YYYY-MM-DDTHH:mm"
      return x.indexOf('T') >= 0 ? x : x.replace(' ', 'T');
    }
    try {
      var d = new Date(x);
      if (isNaN(d.getTime())) return null;
      var pad = function (n) { return String(n).padStart(2, '0'); };
      return (
        d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) +
        'T' + pad(d.getHours()) + ':' + pad(d.getMinutes())
      );
    } catch (_) { return null; }
  }

  // -----------------------------
  // Escalas (Auto / Diario / Semanal)
  // -----------------------------
  function setScale(gd, scale) {
    var ops = { 'xaxis.dtick': null };
    if (scale === 'daily')   ops['xaxis.dtick'] = 24 * 60 * 60 * 1000;   // 1 día
    if (scale === 'weekly')  ops['xaxis.dtick'] = 7 * 24 * 60 * 60 * 1000; // 7 días
    Plotly.relayout(gd, ops);
  }

  function activate(btn) {
    var container = btn.closest('.chart-card');
    $('.btn-scale', container).forEach(function (b) { b.classList.remove('active'); });
    btn.classList.add('active');
  }

  // -----------------------------
  // Card principal (si tu template la usa)
  // -----------------------------
  function renderCard(card) {
    var figStr = card.getAttribute('data-chart') || '{}';
    var fig;
    try { fig = JSON.parse(figStr); } catch (e) { fig = {}; }
    fig = fig || {};
    fig.data = Array.isArray(fig.data) ? fig.data : [];
    fig.layout = (fig.layout && typeof fig.layout === 'object') ? fig.layout : {};

    var div = $('.chart', card)[0];
    if (!div) return;

    fig.layout = Object.assign({
      paper_bgcolor: 'white',
      plot_bgcolor: 'white',
      hovermode: 'x unified',
      margin: { l: 70, r: 20, t: 20, b: 80 },
      xaxis: { type: 'date', tickformat: '%Y-%m-%d' },
      yaxis: { fixedrange: true },
      dragmode: 'pan',               // Pan activo por defecto
      showlegend: true
    }, fig.layout);

    var config = {
      displayModeBar: true,
      scrollZoom: true,
      displaylogo: false,
      modeBarButtonsToRemove: ['select2d', 'lasso2d', 'hoverClosestCartesian', 'hoverCompareCartesian']
    };

    Plotly.newPlot(div, fig.data, fig.layout, config);

    // Botones de escala
    $('.btn-scale', card).forEach(function (btn) {
      btn.addEventListener('click', function () {
        activate(btn);
        setScale(div, btn.getAttribute('data-scale'));
      });
    });
  }

  // -----------------------------
  // Gráficos por variable
  // -----------------------------
  function renderVarChart(el) {
    var raw = readSeriesFromScript(el) || [];
    var xs = [], ys = [];

    for (var i = 0; i < raw.length; i++) {
      var p = raw[i] || {};
      var xRaw = p.x != null ? p.x : p.fecha;
      var yRaw = (typeof p.y !== 'undefined') ? p.y : p.valor;

      var x = toLocalDateStr(xRaw);
      var y = (yRaw === null || typeof yRaw === 'undefined') ? null : Number(yRaw);

      if (x && y !== null && !Number.isNaN(y)) {
        xs.push(String(x));
        ys.push(y);
      }
    }

    var vmin = parseFloat(el.getAttribute('data-vmin'));
    var vmax = parseFloat(el.getAttribute('data-vmax'));
    var hasMin = !Number.isNaN(vmin);
    var hasMax = !Number.isNaN(vmax);
    var title = el.getAttribute('data-title') || '';

    var traces = [];

    // Banda min–max (simplificada a 2 trazas)
    if (xs.length && hasMin && hasMax) {
      // 1) Línea superior (Max)
      traces.push({
        x: xs, y: xs.map(function () { return vmax; }),
        mode: 'lines', name: 'Max', line: { width: 2 }
      });
      // 2) Línea inferior (Min) con relleno hasta la previa (Max)
      traces.push({
        x: xs, y: xs.map(function () { return vmin; }),
        mode: 'lines',
        name: 'Rango (min–max)',
        fill: 'tonexty',
        fillcolor: 'rgba(0,188,212,0.10)',
        line: { width: 0.5 },
        hoverinfo: 'skip'
      });
    }

    // Serie principal
    traces.push({
      x: xs, y: ys, mode: 'lines+markers',
      name: title || el.id,
      marker: { size: 6 }, line: { width: 2 },
      hovertemplate: '%{x|%Y-%m-%d %H:%M}<br>%{y}<extra></extra>'
    });

    // Puntos fuera de rango
    if (xs.length && (hasMin || hasMax)) {
      var xo = [], yo = [], to = [];
      for (var j = 0; j < ys.length; j++) {
        var yy = ys[j];
        if ((hasMin && yy < vmin) || (hasMax && yy > vmax)) {
          xo.push(xs[j]); yo.push(yy); to.push(Number(yy).toFixed(3));
        }
      }
      if (xo.length) {
        traces.push({
          x: xo, y: yo, mode: 'markers+text', name: 'Fuera de rango',
          marker: { size: 9 },
          text: to, textposition: 'top center',
          hovertemplate: '%{x|%Y-%m-%d %H:%M}<br>%{y}<extra>Fuera de rango</extra>'
        });
      }
    }

    var layout = {
      margin: { l: 60, r: 20, t: 28, b: 60 },
      hovermode: 'x unified',
      xaxis: { title: 'Fecha', type: 'date', tickformat: '%Y-%m-%d' },
      yaxis: { fixedrange: true },
      dragmode: 'pan',          // Pan activo por defecto
      showlegend: true
    };
    if (title) layout.title = { text: title, x: 0.02, xanchor: 'left', font: { size: 13 } };

    Plotly.newPlot(el, traces, layout, {
      displayModeBar: false,    // Limpio para reporte
      responsive: true
    });
  }

  // -----------------------------
  // Arranque
  // -----------------------------
  function start() {
    // Cards “principales” (si existen en el template)
    $('.chart-card').forEach(renderCard);
    // Gráficos por variable
    $('.var-chart').forEach(renderVarChart);
  }

  // Exponer start para que el HTML lo invoque tras cargar Plotly (CDN)
  window.__reportesStart = start;
})();
