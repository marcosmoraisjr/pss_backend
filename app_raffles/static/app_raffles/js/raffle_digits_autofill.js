(function () {
  document.addEventListener("DOMContentLoaded", function () {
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

    if (!digitsField || !maxTicketsField || !maxTicketsUserField) return;

    function parseIntSafe(v) {
      var n = parseInt(v, 10);
      return isNaN(n) ? null : n;
    }

    function updateSuggestedValues() {
      const digits = parseIntSafe(digitsField.value);
      if (!digits || digits < 1 || digits > 10) return;

      const possibilities = Math.pow(10, digits);

      // Preenche somente se estiver vazio, zero ou igual a string vazia
      if (!maxTicketsField.value || maxTicketsField.value === "0") {
        maxTicketsField.value = possibilities;
        // dispara evento change para event listeners que possam existir
        maxTicketsField.dispatchEvent(new Event("change", { bubbles: true }));
      }

      if (!maxTicketsUserField.value || maxTicketsUserField.value === "0") {
        maxTicketsUserField.value = possibilities;
        maxTicketsUserField.dispatchEvent(new Event("change", { bubbles: true }));
      }
    }

    digitsField.addEventListener("change", updateSuggestedValues);
    digitsField.addEventListener("input", updateSuggestedValues);
    // Executa ao carregar a página
    updateSuggestedValues();
  });
})();
