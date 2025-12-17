/* kpi-finished-raffles.js
   Consulta /metrics/finished-raffles/ e atualiza o elemento target.
   Leitura de atributos do próprio <script>:
     - data-active-endpoint: URL da API
     - data-target-id: id do elemento que receberá o número
     - data-json-key: chave no JSON com o valor numérico
*/

(function () {
  "use strict";

  // função utilitária: atualizar texto do elemento
  function setText(id, value) {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = (value === null || value === undefined) ? 0 : String(value);
  }

  // tenta extrair primeiro número encontrado no objeto JSON (fallback)
  function extractFirstNumber(obj) {
    if (!obj) return 0;
    if (typeof obj === "number") return obj;
    if (typeof obj === "string" && /^\d+$/.test(obj)) return Number(obj);
    if (Array.isArray(obj)) return obj.length;
    if (typeof obj === "object") {
      for (const k in obj) {
        if (!Object.prototype.hasOwnProperty.call(obj, k)) continue;
        const v = obj[k];
        if (typeof v === "number") return v;
        if (Array.isArray(v)) return v.length;
      }
    }
    return 0;
  }

  // função de parsing principal: pega a chave data-json-key no JSON
  function parseByKey(json, key) {
    if (!json) return 0;
    if (!key) return extractFirstNumber(json);
    // suporte a caminho com pontos (ex: "data.count")
    const parts = String(key).split('.');
    let cur = json;
    for (let p of parts) {
      if (cur === null || cur === undefined) return 0;
      cur = cur[p];
    }
    // se encontrado número direto
    if (typeof cur === 'number') return cur;
    // se é array
    if (Array.isArray(cur)) return cur.length;
    // se é string numérica
    if (typeof cur === 'string' && /^\d+$/.test(cur)) return Number(cur);
    // fallback
    return extractFirstNumber(cur);
  }

  function load() {
    // pega atributos do tag <script> que carrega este arquivo
    const script = document.currentScript || (function(){
      // fallback: pega último script (não ideal, mas robusto)
      const s = document.getElementsByTagName('script');
      return s[s.length - 1];
    })();

    const url = script ? (script.getAttribute('data-active-endpoint') || script.getAttribute('data-endpoint')) : null;
    const targetId = script ? (script.getAttribute('data-target-id') || 'kpi-raffles-sorteadas') : 'kpi-raffles-sorteadas';
    const jsonKey = script ? (script.getAttribute('data-json-key') || 'finished_raffles') : 'finished_raffles';

    const endpoint = (url && url !== 'null') ? url : "/api/v1/metrics/finished-raffles/";

    console.info("[kpi-finished] endpoint:", endpoint, "target:", targetId, "jsonKey:", jsonKey);

    fetch(endpoint, { credentials: "same-origin", method: "GET", headers: { "Accept": "application/json" } })
      .then(response => {
        if (!response.ok) {
          console.warn("[kpi-finished] fetch não OK:", response.status, response.statusText);
          // não sobrescrever valor existente (evita zeraar KPIs ao receber 401/403)
          return null;
        }
        return response.json().catch((e) => {
          console.warn("[kpi-finished] resposta não é JSON:", e);
          return null;
        });
      })
      .then(json => {
        if (!json) return;
        const value = parseByKey(json, jsonKey);
        setText(targetId, value);
      })
      .catch(err => {
        console.error("[kpi-finished] erro ao buscar KPI:", err);
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", load);
  } else {
    load();
  }

})();
