document.addEventListener('DOMContentLoaded', function() {
    // Função para traduzir o texto de um elemento
    function translateText(selector, newText) {
        // Encontra todos os links dentro do menu de usuário (li.user-footer a)
        const links = document.querySelectorAll(selector);

        links.forEach(link => {
            // Remove espaços extras e verifica se o texto original bate com o esperado
            const originalText = link.textContent.trim();

            if (originalText === "Account" || originalText === "See Profile") {
                // Traduz o texto
                link.textContent = newText;
            }
        });
    }

    // Tradução para "Account" (Minha Conta)
    // O seletor exato depende da estrutura HTML final, mas este é o mais provável:
    const accountSelector = 'li.user-footer a[href*="password_change"]';
    
    // Tentativa 1: Buscar por texto nos links do footer
    document.querySelectorAll('li.user-footer a').forEach(link => {
        const text = link.textContent.trim();
        
        // Traduzindo "Account" (geralmente é o link de Alterar Senha)
        if (text === 'Account') {
            link.textContent = 'Minha Conta';
            // Opcional: Adicionar o ícone novamente, se tiver sumido
            // link.insertAdjacentHTML('afterbegin', '<i class="fas fa-user-cog mr-2"></i> ');
        }
        
        // Traduzindo "See Profile" (Se o link de perfil estiver teimoso)
        if (text === 'See Profile') {
            link.textContent = 'Ver Perfil';
            // Opcional: Adicionar o ícone novamente
            // link.insertAdjacentHTML('afterbegin', '<i class="fas fa-id-card mr-2"></i> ');
        }
    });

    // Se a tradução acima não funcionar, podemos tentar uma busca genérica,
    // mas a busca no 'user-footer' é mais precisa.
});