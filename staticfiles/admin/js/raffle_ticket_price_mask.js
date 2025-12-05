document.addEventListener("DOMContentLoaded", function () {
  const input = document.getElementById("id_ticket_price");
  if (!input) return;

  function formatBRLWithPrefix(value) {
    const onlyDigits = (value || "").replace(/\D/g, "");
    const intValue = parseInt(onlyDigits || "0", 10);

    const formattedNumber = (intValue / 100).toLocaleString("pt-BR", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });

    return "R$ " + formattedNumber;
  }

  if (input.value) {
    input.value = formatBRLWithPrefix(input.value);
  }

  input.addEventListener("input", function () {
    const raw = input.value;
    input.value = formatBRLWithPrefix(raw);

    const length = input.value.length;
    input.setSelectionRange(length, length);
  });

  const form = input.form;
  if (form) {
    form.addEventListener("submit", function () {
      const digits = input.value.replace(/\D/g, "");

      if (!digits) {
        input.value = "";
        return;
      }

      const intValue = parseInt(digits, 10);
      const reaisString = (intValue / 100)
        .toFixed(2)
        .replace(".", ",");

      input.value = reaisString;
    });
  }
});
