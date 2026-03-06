(function () {
  function $all(sel, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(sel));
  }

  function qs(params) {
    var s = [];
    Object.keys(params).forEach(function (k) {
      var v = params[k];
      if (v === null || typeof v === "undefined" || v === "") return;
      s.push(encodeURIComponent(k) + "=" + encodeURIComponent(String(v)));
    });
    return s.join("&");
  }

  function getApiUrl() {
    return window.REPORTES_API_GRAFICO || null;
  }

  function numOrNull(x) {
    var n = Number(x);
    return Number.isFinite(n) ? n : null;
  }

  function ensureMinHeight(el, px) {
    try {
      var h = el.getBoundingClientRect().height;
      if (!h || h < px) el.style.height = px + "px";
    } catch (e) {}
  }

  function renderVarChart(el, payload) {
    var labels = Array.isArray(payload.labels) ? payload.labels : [];
    var values = Array.isArray(payload.values) ? payload.values : [];

    var xs = [];
    var ys = [];
    for (var i = 0; i < labels.length; i++) {
      var x = labels[i];
      if (!x) continue;
      xs.push(String(x));
      ys.push(numOrNull(values[i]));
    }

    var hasNumber = false;
    for (var k = 0; k < ys.length; k++) {
      if (ys[k] !== null) { hasNumber = true; break; }
    }
    if (!xs.length || !hasNumber) {
      el.innerHTML = '<div style="color:#999;font-size:12px;">Sin datos para el rango.</div>';
      return;
    }

    var vmin = numOrNull(payload.min);
    var vmax = numOrNull(payload.max);
    var hasMin = vmin !== null;
    var hasMax = vmax !== null;

    var title = el.getAttribute("data-var-label") || payload.var || "";

    // Colores (como tu ejemplo)
    var COLOR_SERIE = "#1b7f2a"; // verde
    var COLOR_MIN   = "#d62828"; // rojo
    var COLOR_MAX   = "#21b6c7"; // celeste

    // evita que se aplaste (leyenda arriba)
    ensureMinHeight(el, 260);

    var traces = [];

    // Serie principal (valores)
    traces.push({
      x: xs,
      y: ys,
      type: "scatter",
      mode: "lines+markers",
      name: title || "Valores",
      marker: { size: 6, symbol: "square", color: COLOR_SERIE },
      line: { width: 2, color: COLOR_SERIE },
      connectgaps: false,
      hovertemplate: "%{x}<br>%{y}<extra></extra>"
    });

    // MIN (círculo) en cada fecha
    if (hasMin) {
      var yMin = xs.map(function () { return vmin; });
      traces.push({
        x: xs,
        y: yMin,
        type: "scatter",
        mode: "lines+markers",
        name: "Valor mínimo",
        line: { width: 2, dash: "dot", color: COLOR_MIN },
        marker: { size: 7, symbol: "circle", color: COLOR_MIN },
        hoverinfo: "skip"
      });
    }

    // MAX (triángulo) en cada fecha
    if (hasMax) {
      var yMax = xs.map(function () { return vmax; });
      traces.push({
        x: xs,
        y: yMax,
        type: "scatter",
        mode: "lines+markers",
        name: "Valor máximo",
        line: { width: 2, dash: "dot", color: COLOR_MAX },
        marker: { size: 8, symbol: "triangle-up", color: COLOR_MAX },
        hoverinfo: "skip"
      });
    }

    // Fuera de rango: puntos rojos con texto
    if (hasMin || hasMax) {
      var xo = [], yo = [], to = [];
      for (var j = 0; j < ys.length; j++) {
        var yy = ys[j];
        if (yy === null) continue;
        if ((hasMin && yy < vmin) || (hasMax && yy > vmax)) {
          xo.push(xs[j]);
          yo.push(yy);
          to.push(String(yy));
        }
      }
      if (xo.length) {
        traces.push({
          x: xo,
          y: yo,
          type: "scatter",
          mode: "markers+text",
          name: "Fuera de rango",
          marker: { size: 8, color: COLOR_MIN },
          text: to,
          textposition: "top center",
          hovertemplate: "%{x}<br>%{y}<extra>Fuera de rango</extra>"
        });
      }
    }

    var h = 260;
    try {
      h = Math.max(260, Math.round(el.getBoundingClientRect().height || 260));
    } catch (e) {}

    var layout = {
      height: h,
      margin: { l: 55, r: 12, t: 35, b: 90 },

      paper_bgcolor: "white",
      plot_bgcolor: "white",
      showlegend: true,
      hovermode: false,
      dragmode: false,

      // Leyenda arriba con marco negro y separación (no se monta con el borde)
      legend: {
        orientation: "h",
        x: 0.5,
        xanchor: "center",
        y: 1.25,
        yanchor: "top",
        bgcolor: "rgba(255,255,255,0.98)",
        bordercolor: "black",
        borderwidth: 1
      },

      // Marco negro REAL (rectángulo alrededor del área del gráfico)
      shapes: [
        {
          type: "rect",
          xref: "paper",
          yref: "paper",
          x0: 0,
          y0: 0,
          x1: 1,
          y1: 1,
          line: { color: "black", width: 1 },
          fillcolor: "rgba(0,0,0,0)"
        }
      ],

      xaxis: {
        title: "Fecha",
        type: "category",
        tickangle: -90,
        tickfont: { size: 9 },
        showgrid: true,
        gridcolor: "rgba(0,0,0,0.15)",
        showline: true,
        linecolor: "black",
        linewidth: 1,
        mirror: true
      },

      yaxis: {
        showgrid: true,
        gridcolor: "rgba(0,0,0,0.15)",
        showline: true,
        linecolor: "black",
        linewidth: 1,
        mirror: true,
        fixedrange: true
      }
    };

    Plotly.newPlot(el, traces, layout, { displayModeBar: false, responsive: true });
  }

  function renderVarChartFromApi(el) {
    var api = getApiUrl();
    if (!api) {
      el.innerHTML = '<div style="color:#999;font-size:12px;">No hay URL de API (REPORTES_API_GRAFICO).</div>';
      return;
    }

    var equipoId = el.getAttribute("data-equipo-id");
    var muestraId = el.getAttribute("data-muestra-id");
    var varCode = el.getAttribute("data-var-code");
    var fi = el.getAttribute("data-fi");
    var ff = el.getAttribute("data-ff");

    if (!equipoId || !varCode) {
      el.innerHTML = '<div style="color:#999;font-size:12px;">Faltan datos del gráfico.</div>';
      return;
    }

    var url = api + "?" + qs({
      equipo_id: equipoId,
      var: varCode,
      var_code: varCode,
      muestra_id: muestraId,
      fi: fi,
      ff: ff
    });

    fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } })
      .then(function (r) { return r.json(); })
      .then(function (data) {
        if (!data || data.ok !== true) {
          el.innerHTML = '<div style="color:#999;font-size:12px;">Sin datos para graficar.</div>';
          return;
        }
        renderVarChart(el, data);
      })
      .catch(function () {
        el.innerHTML = '<div style="color:#999;font-size:12px;">Error cargando datos del gráfico.</div>';
      });
  }

  function start() {
    var charts = $all(".var-chart");
    if (!charts.length) return;

    if (typeof Plotly === "undefined") {
      charts.forEach(function (el) {
        el.innerHTML = '<div style="color:#a00;font-size:12px;">Plotly NO cargó (CDN bloqueado o script no llegó).</div>';
      });
      return;
    }

    charts.forEach(renderVarChartFromApi);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();