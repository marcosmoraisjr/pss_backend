// app_audit/static/app_audit/js/admin_audit_menu.js
(function () {
    function replaceAppUsersWithAudit() {
        // Seletores comuns do Jazzmin / AdminLTE
        const sidebar = document.querySelector(".nav-sidebar");
        if (!sidebar) return;

        sidebar.querySelectorAll("li.nav-item > a").forEach(link => {
            const textSpan = link.querySelector("p");
            if (!textSpan) return;

            const text = textSpan.textContent.trim();

            // 🔁 Substitui App_Users → Auditoria
            if (text === "App_Users") {
                textSpan.textContent = "Auditoria";

                // 🎨 Troca o ícone (opcional)
                const icon = link.querySelector("i");
                if (icon) {
                    icon.className = "fas fa-clipboard-check nav-icon";
                }
            }
        });
    }

    // Executa ao carregar
    document.addEventListener("DOMContentLoaded", replaceAppUsersWithAudit);

    // Fallback para navegação dinâmica (Jazzmin usa PJAX)
    document.addEventListener("pjax:end", replaceAppUsersWithAudit);
})();
