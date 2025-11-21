(function () {
    const formatter = new Intl.NumberFormat("pt-BR", {
        style: "currency",
        currency: "BRL",
        minimumFractionDigits: 2,
    });

    function formatValue(value) {
        const digits = (value || "").replace(/\D/g, "");
        if (!digits) {
            return "";
        }
        const cents = parseInt(digits, 10);
        const normalized = cents / 100;
        return formatter.format(normalized);
    }

    function attachMask(input) {
        const handle = (event) => {
            const formatted = formatValue(event.target.value);
            event.target.value = formatted;
        };

        input.addEventListener("input", handle);
        input.addEventListener("focus", handle);

        if (input.value) {
            input.value = formatValue(input.value);
        }
    }

    document.addEventListener("DOMContentLoaded", function () {
        document
            .querySelectorAll(".raffle-price-input")
            .forEach((input) => attachMask(input));
    });
})();
