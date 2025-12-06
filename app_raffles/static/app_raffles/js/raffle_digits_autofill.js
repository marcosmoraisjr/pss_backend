(function () {
  document.addEventListener("DOMContentLoaded", function () {
    console.log("[raffle_digits_autofill] loaded", window.location.href);

    // tenta por id exato
    function byIdOrName(id, name) {
      var el = document.querySelector("#" + id);
      if (el) return el;
      // busca por qualquer id que termine com id (para formsets/prefixes)
      el = document.querySelector("[id$='-" + id + "']");
      if (el) return el;
      // fallback: por name
      el = document.querySelector("[name='" + name + "']");
      if (el) return el;
      // também por name com prefix (ex: form-0-field)
      el = document.querySelector("[name$='-" + name + "']");
      return el;
    }

    const digitsField = byIdOrName("id_digits_per_ticket", "digits_per_ticket");
    const maxTicketsField = byIdOrName("id_max_tickets", "max_tickets");
    const maxTicketsUserField = byIdOrName("id_max_tickets_per_user", "max_tickets_per_user");

    if (!digitsField || !maxTicketsField || !maxTicketsUserField) {
      console.log("[raffle_digits_autofill] campos não encontrados", {
        digits: !!digitsField,
        maxTickets: !!maxTicketsField,
        maxTicketsUser: !!maxTicketsUserField,
      });
      return;
    }

    function parseIntSafe(v) {
      var n = parseInt(v, 10);
      return isNaN(n) ? null : n;
    }

    function updateSuggestedValues() {
      const digits = parseIntSafe(digitsField.value);
      if (!digits || digits < 1 || digits > 10) return;

      const possibilities = Math.pow(10, digits);

      // Agora sempre atualiza os campos
      maxTicketsField.value = possibilities;
      maxTicketsField.dispatchEvent(new Event("change", { bubbles: true }));

      maxTicketsUserField.value = possibilities;
      maxTicketsUserField.dispatchEvent(new Event("change", { bubbles: true }));

      console.log("[raffle_digits_autofill] updated", { digits: digits, possibilities: possibilities });
    }

    digitsField.addEventListener("change", updateSuggestedValues);
    digitsField.addEventListener("input", updateSuggestedValues);
    // Executa ao carregar a página
    updateSuggestedValues();
  });
})();
