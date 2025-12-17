/* kpi-active-raffles.js
   Faz a requisição específica para rifas ativas.
   Endpoint padrão: /api/v1/metrics/active-raffles/
*/

(function () {
  "use strict";

  function setText(id, value) {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = (value === null || value === undefined) ? 0 : String(value);
  }

  function parseActiveResponse(json) {
    if (!json) return 0;
    if (typeof json.count === 'number') return json.count;
    if (typeof json.active === 'number') return json.active;
    if (typeof json.active_raffles === 'number') return json.active_raffles;
    if (typeof json.value === 'number') return json.value;
    if (json.data) {
      if (typeof json.data.count === 'number') return json.data.count;
      if (Array.isArray(json.data)) return json.data.length;
    }
    if (Array.isArray(json.results)) return json.results.length;
    if (Array.isArray(json)) return json.length;
    for (const k in json) {
      if (Object.prototype.hasOwnProperty.call(json,k)) {
        const v = json[k];
        if (typeof v === 'number') return v;
      }
    }
    return 0;
  }

  function loadActiveRafflesKPI() {
    const url = "/api/v1/metrics/active-raffles/";
    console.info("[dashboard:kpi-active] endpoint:", url);

    fetch(url, { credentials: "same-origin", method: "GET", headers: { "Accept": "application/json" } })
      .then(resp => {
        if (!resp.ok) {
          console.warn("[dashboard:kpi-active] fetch não OK:", resp.status);
          return null;
        }
        return resp.json().catch(() => null);
      })
      .then(json => {
        if (!json) return;
        const value = parseActiveResponse(json);
        setText("kpi-raffles-ativas", value);
      })
      .catch(err => {
        console.error("[dashboard:kpi-active] erro ao buscar active-raffles:", err);
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", loadActiveRafflesKPI);
  } else {
    loadActiveRafflesKPI();
  }

})();
