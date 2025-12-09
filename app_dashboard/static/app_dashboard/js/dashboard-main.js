/* dashboard-main.js
   Script principal do dashboard - arquivo completo.
   Usa endpoint padrão: /api/v1/raffles/metrics/
*/

(function () {
  const endpoint = "/api/v1/raffles/metrics/";
  console.info("[dashboard] endpoint:", endpoint);

  function setText(id, value) {
    const el = document.getElementById(id);
    if (el) el.textContent = (value === null || value === undefined) ? 0 : value;
  }

  function destroyChartIfExists(chartObj) {
    try { if (chartObj && typeof chartObj.destroy === "function") chartObj.destroy(); } catch (e) { console.warn(e); }
  }

  function tryDateFormat(value) {
    if (!value) return "";
    if (typeof value === "number") {
      const ms = (value > 1e10) ? value : value * 1000;
      const d = new Date(ms);
      if (!isNaN(d.getTime())) return d.toLocaleDateString("pt-BR") + " " + d.toLocaleTimeString("pt-BR").replace(/^00:00:00$/, "");
      return String(value);
    }
    if (typeof value === "string") {
      if (/^\d{2}\/\d{2}\/\d{4}/.test(value)) return value;
      const d = new Date(value);
      if (!isNaN(d.getTime())) return d.toLocaleDateString("pt-BR") + " " + d.toLocaleTimeString("pt-BR").replace(/^00:00:00$/, "");
      return value;
    }
    return String(value);
  }

  function normalizeStatus(raw) {
    if (!raw) return "";
    const s = String(raw).trim().toLowerCase();
    if (["active","ativo","ativa"].includes(s)) return "ativa";
    if (["closed","encerrada","encerrado"].includes(s)) return "encerrada";
    if (["drawn","sorteada","sorteado"].includes(s)) return "sorteada";
    if (["cancelled","cancelada","cancelado"].includes(s)) return "cancelada";
    if (s.includes("ativ")) return "ativa";
    if (s.includes("sort") || s.includes("sorte") || s.includes("draw")) return "sorteada";
    if (s.includes("cancel")) return "cancelada";
    if (s.includes("encerr") || s.includes("clos")) return "encerrada";
    return s;
  }

  function statusBadgeHtml(s) {
    if (!s) return '<span class="badge rounded-pill bg-light text-dark">—</span>';
    switch (s) {
      case "ativa": return '<span class="badge rounded-pill bg-success">Ativa</span>';
      case "sorteada": return '<span class="badge rounded-pill bg-primary">Sorteada</span>';
      case "cancelada": return '<span class="badge rounded-pill bg-secondary">Cancelada</span>';
      case "encerrada": return '<span class="badge rounded-pill bg-dark">Encerrada</span>';
      default: return `<span class="badge rounded-pill bg-light text-dark">${String(s)}</span>`;
    }
  }

  function extractRafflesArray(data) {
    if (!data) return [];
    if (Array.isArray(data.nearest_raffles)) return data.nearest_raffles;
    if (Array.isArray(data.results)) return data.results;
    if (Array.isArray(data.data)) return data.data;
    for (const k in data) {
      if (Array.isArray(data[k]) && data[k].length && typeof data[k][0] === "object") return data[k];
    }
    return [];
  }

  function escapeHtml(unsafe) {
    if (!unsafe) return "";
    return String(unsafe).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
                         .replace(/"/g, "&quot;").replace(/'/g, "&#039;");
  }

  fetch(endpoint, { credentials: "same-origin" })
    .then(res => {
      if (!res.ok) throw new Error("HTTP " + res.status);
      return res.json();
    })
    .then(data => {
      console.info("[dashboard] payload recebido:", data);

      const sc = data?.raffles?.status_counts || data?.counts || {};
      setText("kpi-raffles-ativas", sc.ativa ?? sc.active ?? 0);
      setText("kpi-raffles-sorteadas", sc.sorteada ?? sc.drawn ?? 0);
      setText("kpi-raffles-canceladas", sc.cancelada ?? sc.cancelled ?? 0);
      setText("kpi-raffles-encerradas", sc.encerrada ?? sc.closed ?? 0);

      const t = data?.tickets || {};
      setText("kpi-tickets-free", t.a_venda ?? t.available ?? 0);
      setText("kpi-tickets-sold", t.vendidos ?? t.sold ?? 0);

      const candidateNearestArray = extractRafflesArray(data);
      const table = document.getElementById("tableNearestRaffles");
      if (table) {
        const thead = table.querySelector("thead");
        const tbody = table.querySelector("tbody");
        thead.innerHTML = "";
        tbody.innerHTML = "";

        if (!Array.isArray(candidateNearestArray) || candidateNearestArray.length === 0) {
          thead.innerHTML = `<tr><th>#</th><th>Nenhuma coluna</th></tr>`;
          tbody.innerHTML = `<tr><td colspan="2" class="text-muted">Sem rifas retornadas.</td></tr>`;
        } else {
          // simplificado: cabeçalho básico
          thead.innerHTML = `<tr><th>#</th><th>ID</th><th>Nome</th><th>Status</th><th>Data</th></tr>`;
          tbody.innerHTML = candidateNearestArray.slice(0,5).map((r,i) => {
            const sraw = r.status_display ?? r.status ?? r.state ?? "";
            const sn = normalizeStatus(sraw);
            const name = r.title ?? r.name ?? r.raffle ?? r.titulo ?? "";
            const dt = r.draw_date_pt ?? r.draw_date_iso ?? r.draw_date ?? r.dt_sorteio ?? r.data ?? "";
            return `<tr>
              <th scope="row">${i+1}</th>
              <td>${r.id ?? r.pk ?? ""}</td>
              <td>${escapeHtml(name)}</td>
              <td>${statusBadgeHtml(sn)}</td>
              <td>${tryDateFormat(dt)}</td>
            </tr>`;
          }).join("");
        }
      }

      const ativaCount = sc.ativa ?? sc.active ?? 0;
      const sorteadaCount = sc.sorteada ?? sc.drawn ?? 0;
      const canceladaCount = sc.cancelada ?? sc.cancelled ?? 0;
      const encerradaCount = sc.encerrada ?? sc.closed ?? 0;
      const statusCountsArray = [ativaCount, sorteadaCount, canceladaCount, encerradaCount];
      const statusLabels = ["Ativas", "Sorteadas", "Canceladas", "Encerradas"];

      const elRifas = document.getElementById("chartRifasGeral");
      if (elRifas) {
        destroyChartIfExists(elRifas._chart);
        elRifas._chart = new Chart(elRifas, {
          type: "doughnut",
          data: { labels: statusLabels, datasets: [{ data: statusCountsArray, backgroundColor: ["#22c55e","#3b82f6","#6b7280","#ef4444"] }] },
          options: { responsive:true, maintainAspectRatio:true, cutout:"65%", plugins:{ legend:{position:"bottom"} } }
        });
      }

      const elPizza = document.getElementById("chartBilhetesPizza");
      if (elPizza) {
        destroyChartIfExists(elPizza._chart);
        elPizza._chart = new Chart(elPizza, {
          type:"doughnut",
          data:{ labels:["Em aberto","À venda","Em caixa","Vendidos"], datasets:[{ data:[ (data?.tickets?.em_aberto ?? 0), (data?.tickets?.a_venda ?? data?.tickets?.available ?? 0), (data?.tickets?.em_caixa ?? 0), (data?.tickets?.vendidos ?? data?.tickets?.sold ?? 0) ], backgroundColor:["#f59e0b","#60a5fa","#a78bfa","#10b981"] }] },
          options:{ responsive:true, maintainAspectRatio:true, cutout:"40%", plugins:{ legend:{position:"bottom"} } }
        });
      }

    })
    .catch(err => {
      console.error("[dashboard] erro ao buscar métricas:", err);
      const t1 = document.getElementById("tableNearestRaffles");
      if (t1) t1.querySelector("tbody").innerHTML = '<tr><td colspan="2" class="text-muted">Erro ao carregar dados.</td></tr>';
    });

})();
