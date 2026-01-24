(function () {
  document.addEventListener("DOMContentLoaded", function () {
    const ticketPriceField = document.getElementById("id_ticket_price");
    const maxTicketsField = document.getElementById("id_max_tickets");
    const prizeCostField = document.getElementById("id_prize_cost");

    if (!ticketPriceField || !maxTicketsField || !prizeCostField) {
      return;
    }

    // Campos readonly são renderizados como divs no Django Admin
    const revenueContainer = document.querySelector(".field-expected_revenue .readonly");
    const profitContainer = document.querySelector(".field-expected_profit .readonly");

    if (!revenueContainer || !profitContainer) {
      return;
    }

    function formatBRL(value) {
      if (value === null || isNaN(value)) return "—";
      return "R$ " + value.toLocaleString("pt-BR", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      });
    }

    function parseTicketPrice() {
      // O campo pode ter formato "R$ 10,00" ou "1000" (centavos)
      const raw = ticketPriceField.value || "";
      const digits = raw.replace(/\D/g, "");
      if (!digits) return 0;
      // Valor está em centavos, converte para reais
      return parseInt(digits, 10) / 100;
    }

    function parsePrizeCost() {
      // Formato brasileiro: "1.234,56" ou "1234,56"
      const raw = prizeCostField.value || "";
      // Remove pontos de milhar e troca vírgula por ponto
      const normalized = raw.replace(/\./g, "").replace(",", ".");
      const value = parseFloat(normalized);
      return isNaN(value) ? 0 : value;
    }

    function parseMaxTickets() {
      const raw = maxTicketsField.value || "";
      const value = parseInt(raw.replace(/\D/g, ""), 10);
      return isNaN(value) ? 0 : value;
    }

    function updateFinancials() {
      const ticketPrice = parseTicketPrice();
      const maxTickets = parseMaxTickets();
      const prizeCost = parsePrizeCost();

      const expectedRevenue = ticketPrice * maxTickets;
      const expectedProfit = expectedRevenue - prizeCost;

      revenueContainer.textContent = formatBRL(expectedRevenue);
      profitContainer.textContent = formatBRL(expectedProfit);
    }

    // Escuta mudanças nos campos
    ticketPriceField.addEventListener("input", updateFinancials);
    ticketPriceField.addEventListener("change", updateFinancials);
    maxTicketsField.addEventListener("input", updateFinancials);
    maxTicketsField.addEventListener("change", updateFinancials);
    prizeCostField.addEventListener("input", updateFinancials);
    prizeCostField.addEventListener("change", updateFinancials);

    // Calcula ao carregar
    updateFinancials();
  });
})();
