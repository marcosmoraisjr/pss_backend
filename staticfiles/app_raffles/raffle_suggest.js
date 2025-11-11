// app_raffles/static/app_raffles/raffle_suggest.js
// Sugestões dinâmicas para: number_min, number_max, max_tickets_per_user
// - Quando "digits" muda: sugerir number_min = "1" e number_max = "9" repetido x vezes
// - "max_tickets_per_user": acompanha o number_max quando "digits" e/ou number_max mudarem
//   * Atualiza automaticamente se estiver vazio OU se ainda estiver com a sugestão anterior
//   * Se o usuário já digitou manualmente um valor diferente, não sobrescrevemos
// - Nunca sobrescrever um campo que o usuário já editou ("touched")

(function () {
  function clampDigits(x) {
    x = parseInt(x, 10);
    if (isNaN(x) || x <= 0) return 0;
    if (x > 9) x = 9; // limite prático
    return x;
  }

  function repeat9(x) {
    x = clampDigits(x);
    return x > 0 ? "9".repeat(x) : "";
  }

  function onReady(fn) {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", fn);
    } else {
      fn();
    }
  }

  onReady(function () {
    const $digits = document.querySelector('input[name="digits"]');
    const $min = document.querySelector('input[name="number_min"]');
    const $max = document.querySelector('input[name="number_max"]');
    const $maxPerUser = document.querySelector('input[name="max_tickets_per_user"]');

    if (!$digits || !$min || !$max) return;

    // Flags para não sobrescrever se o usuário já editou manualmente
    let minTouched = false;
    let maxTouched = false;
    let maxPerUserTouched = false;

    // Guardamos a última sugestão aplicada para conseguir atualizar o max_per_user
    // quando o usuário não personalizou manualmente.
    let lastSuggestedMax = "";

    if ($min) $min.addEventListener("input", function () { minTouched = true; });
    if ($max) $max.addEventListener("input", function () { maxTouched = true; });
    if ($maxPerUser) $maxPerUser.addEventListener("input", function () { maxPerUserTouched = true; });

    function applySuggestionsFromDigits() {
      const d = clampDigits($digits.value);
      if (!d) return;

      const suggestedMin = "1";
      const suggestedMax = repeat9(d); // "9" repetido d vezes

      // placeholders sempre atualizados
      if ($min) $min.placeholder = suggestedMin;
      if ($max) $max.placeholder = suggestedMax;

      // valores automáticos apenas enquanto não tocados
      if ($min && !minTouched) $min.value = suggestedMin;
      if ($max && !maxTouched && suggestedMax) $max.value = suggestedMax;

      // Atualiza o "Máximo de bilhetes por usuário"
      updateMaxPerUser(suggestedMax);
      lastSuggestedMax = suggestedMax;
    }

    function updateMaxPerUser(targetMax) {
      if (!$maxPerUser) return;

      // Mostrar sugestão como placeholder sempre
      $maxPerUser.placeholder = targetMax || "";

      // Regras de atualização do valor:
      // - Se o usuário NÃO tocou ainda, podemos preencher direto
      // - Se está vazio, preencher
      // - Se está igual à sugestão anterior (lastSuggestedMax), atualizar para a nova sugestão
      const valueNow = $maxPerUser.value || "";
      const shouldUpdate =
        !maxPerUserTouched ||
        valueNow === "" ||
        valueNow === lastSuggestedMax;

      if (shouldUpdate && targetMax) {
        $maxPerUser.value = targetMax;
      }
    }

    function syncMaxPerUserFromMaxField() {
      if (!$max || !$maxPerUser) return;
      const currentMaxValue = $max.value || $max.placeholder || "";
      if (!currentMaxValue) return;

      // Atualiza o max_per_user conforme o number_max,
      // respeitando as regras de não sobrescrever personalização manual.
      updateMaxPerUser(currentMaxValue);
      lastSuggestedMax = currentMaxValue;
    }

    // Eventos
    $digits.addEventListener("input", function () {
      applySuggestionsFromDigits();
      // digits também impacta number_max (e por consequência max_per_user)
      syncMaxPerUserFromMaxField();
    });

    if ($max) {
      // Se o admin alterar manualmente number_max (ou se vier carregado ao editar), refletimos no max_per_user
      $max.addEventListener("input", syncMaxPerUserFromMaxField);
      $max.addEventListener("change", syncMaxPerUserFromMaxField);
    }

    // Inicializa ao abrir (útil ao editar)
    applySuggestionsFromDigits();
    syncMaxPerUserFromMaxField();
  });
})();
