// Aguarda 500ms para garantir que o Jazzmin terminou de manipular a barra lateral.
setTimeout(function() {
    // 1. Localiza o link do Dashboard usando um seletor CSS que identifica o primeiro item de menu.
    const firstMenuItem = document.querySelector('.nav-sidebar > .nav-item:first-child a');
    
    if (firstMenuItem) {
        // 2. Tenta encontrar a tag <p> onde o texto do menu está.
        const dashboardText = firstMenuItem.querySelector('p');
        
        if (dashboardText) {
            // 3. Força a alteração do texto para "Início".
            dashboardText.textContent = 'Início';
            console.log('Dashboard renomeado para Início via JavaScript forçado.');
        }
    }
}, 500);
