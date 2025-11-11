// app_raffles/static/app_raffles/raffle_price_mask.js
// Máscara BRL estável, amigável ao cursor, aceita "1,52" sem travar.
// - Digitação: permite números e UMA vírgula; limita decimais a 2.
// - Sem inserir separador de milhar durante digitação (evita saltos de cursor).
// - No blur: formata como "R$ x.xxx,yy".
// - No submit: envia somente "x,yy" (formato BR), sem "R$" e sem pontos.
// Requer que o campo seja <input type="text"> (veja formfield_overrides no admin).

(function () {
  function onReady(fn) {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", fn);
    } else {
      fn();
    }
  }

  // Mantém apenas dígitos e uma vírgula; limita a 2 casas decimais.
  function sanitizeTyping(str) {
    if (!str) return "";
    str = String(str).replace(/^R\$\s*/i, "");   // remove "R$ " se colado
    str = str.replace(/\s+/g, "");               // remove espaços
    // Remove tudo exceto dígitos e vírgula
    str = str.replace(/[^0-9,]/g, "");
    // Mantém somente a primeira vírgula
    const firstComma = str.indexOf(",");
    if (firstComma !== -1) {
      const left = str.slice(0, firstComma);
      // remove vírgulas do resto
      let right = str.slice(firstComma + 1).replace(/,/g, "");
      // limita a 2 casas decimais
      if (right.length > 2) right = right.slice(0, 2);
      return left + "," + right;
    }
    return str;
  }

  // Aplica milhares + 2 casas para exibição
  function addThousands(intStr) {
    if (!intStr) return "";
    return intStr.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  }

  function formatBRLDisplay(str) {
    const clean = sanitizeTyping(str);
    if (!clean) return "";
    const parts = clean.split(",");
    const i = parts[0] || "0";
    const d = (parts[1] || "").padEnd(2, "0");
    return "R$ " + addThousands(i) + "," + d;
  }

  onReady(function () {
    const field =
      document.querySelector('input[name="ticket_price"]') ||
      document.getElementById("id_ticket_price");
    if (!field) return;

    // Placeholder
    if (!field.value) field.placeholder = "R$ 1,50";

    // Ao focar: remove R$ e pontos para edição natural
    field.addEventListener("focus", function () {
      const v = String(field.value || "");
      const noPrefix = v.replace(/^R\$\s*/i, "").replace(/\./g, "");
      field.value = sanitizeTyping(noPrefix);
    });

    // Durante a digitação: apenas saneia (sem recolocar milhares)
    field.addEventListener("input", function () {
      const before = field.value;
      const after = sanitizeTyping(before);
      if (before !== after) {
        field.value = after; // não forçamos caret manualmente (evita bugs)
      }
    });

    // Ao perder o foco: formata amigável para leitura
    field.addEventListener("blur", function () {
      field.value = formatBRLDisplay(field.value);
    });

    // No submit: manda exatamente "x,yy"
    const form = field.closest("form");
    if (form) {
      form.addEventListener("submit", function () {
        field.value = sanitizeTyping(field.value); // ex.: "1,52"
      });
    }
  });
})();
