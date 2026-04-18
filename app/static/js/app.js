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
})();
