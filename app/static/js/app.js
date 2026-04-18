/**
 * Utilidades UX: toasts Bootstrap, fetch JSON, feedback táctil.
 */
(function () {
  "use strict";

  window.AppIndustrial = window.AppIndustrial || {};

  /**
   * Muestra toast (Bootstrap 5).
   * @param {string} message
   * @param {"success"|"danger"|"warning"|"info"} type
   */
  window.AppIndustrial.toast = function (message, type) {
    type = type || "info";
    var el = document.getElementById("toastTemplate");
    if (!el) return;
    var c = el.cloneNode(true);
    c.removeAttribute("id");
    c.classList.remove("d-none");
    var body = c.querySelector(".toast-body");
    if (body) body.textContent = message;
    c.classList.add(
      type === "success"
        ? "text-bg-success"
        : type === "danger"
        ? "text-bg-danger"
        : type === "warning"
        ? "text-bg-warning"
        : "text-bg-info"
    );
    var holder = document.getElementById("toastHolder");
    if (!holder) return;
    holder.appendChild(c);
    var t = new bootstrap.Toast(c, { delay: 3200 });
    t.show();
    c.addEventListener("hidden.bs.toast", function () {
      c.remove();
    });
  };

  window.AppIndustrial.fetchJson = async function (url, options) {
    var res = await fetch(url, options);
    var data = null;
    try {
      data = await res.json();
    } catch (e) {
      data = null;
    }
    if (!res.ok) {
      var err =
        (data && (data.error || data.message)) || res.statusText || "Error";
      throw new Error(err);
    }
    return data;
  };

  /** Abre input file con capture para cámara en móvil. */
  window.AppIndustrial.triggerCamera = function (inputId) {
    var inp = document.getElementById(inputId);
    if (inp) inp.click();
  };

  /**
   * Búsqueda en vivo: filtra filas/tarjetas mientras se escribe (todas las palabras deben coincidir).
   * @param {object} cfg
   * @param {string|HTMLInputElement} cfg.input - id o elemento del campo de búsqueda
   * @param {string} cfg.rowSelector - selector de cada fila o tarjeta a mostrar/ocultar
   * @param {function(HTMLElement): string} [cfg.getHaystack] - texto indexable; por defecto data-busca
   * @param {string} [cfg.emptyHintId] - elemento a mostrar solo cuando hay texto y 0 coincidencias
   */
  window.AppIndustrial.attachLiveSearch = function (cfg) {
    if (!cfg || !cfg.rowSelector) return;
    var input =
      typeof cfg.input === "string"
        ? document.getElementById(cfg.input) || document.querySelector(cfg.input)
        : cfg.input;
    if (!input) return;

    var getHay =
      cfg.getHaystack ||
      function (row) {
        return row.getAttribute("data-busca") || "";
      };
    var emptyEl = cfg.emptyHintId
      ? document.getElementById(cfg.emptyHintId)
      : null;

    var pending = false;
    function run() {
      var q = (input.value || "").trim().toLowerCase();
      var tokens = q ? q.split(/\s+/).filter(Boolean) : [];
      var rows = document.querySelectorAll(cfg.rowSelector);
      var visible = 0;
      for (var i = 0; i < rows.length; i++) {
        var row = rows[i];
        var hay = (getHay(row) || "").toLowerCase();
        var ok =
          tokens.length === 0 ||
          tokens.every(function (tok) {
            return hay.indexOf(tok) !== -1;
          });
        row.style.display = ok ? "" : "none";
        if (ok) visible++;
      }
      if (emptyEl) {
        emptyEl.classList.toggle(
          "d-none",
          tokens.length === 0 || visible > 0
        );
      }
    }

    function schedule() {
      if (pending) return;
      pending = true;
      requestAnimationFrame(function () {
        pending = false;
        run();
      });
    }

    ["input", "search", "paste"].forEach(function (ev) {
      input.addEventListener(ev, schedule);
    });
    schedule();
  };
})();
