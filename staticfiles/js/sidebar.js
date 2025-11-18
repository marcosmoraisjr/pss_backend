// Aguarda 500ms para garantir que o Jazzmin terminou de manipular o DOM.
setTimeout(function() {
    const NOVO_TEXTO = 'Painel Principal'; // O novo nome desejado
    const TEXTO_ANTIGO = 'Dashboard'; // O nome original do Django Admin
    const NOVO_ICONE_CLASSES = 'nav-icon fas fa-chart-line'; // Ícone de casinha (Home)
    // Se preferir o ícone de velocímetro (Dashboard), use: 'nav-icon fas fa-tachometer-alt'
    
    // Variável para checar se estamos na página inicial do Admin
    const isIndexPage = window.location.pathname === '/admin/' || window.location.pathname === '/admin';

    // === 1. CORRIGE O TEXTO E O ÍCONE NA SIDEBAR (Menu Lateral) ===
    const firstMenuItem = document.querySelector('.nav-sidebar > .nav-item:first-child a');
    
    if (firstMenuItem) {
        const dashboardTextSidebar = firstMenuItem.querySelector('p');
        
        // Altera o texto APENAS se o texto for o nome antigo 'Dashboard'
        if (dashboardTextSidebar && dashboardTextSidebar.textContent.trim() === TEXTO_ANTIGO) {
            dashboardTextSidebar.textContent = NOVO_TEXTO;
            console.log('Sidebar renomeada para Painel.');
            
            // 🚨 NOVO: MUDANÇA DO ÍCONE 🚨
            const iconElement = firstMenuItem.querySelector('i.nav-icon');
            if (iconElement) {
                // Remove todas as classes atuais do ícone e adiciona as novas
                iconElement.className = NOVO_ICONE_CLASSES;
                console.log('Ícone da Sidebar alterado.');
            }
        }
    }
    
    // === 2. CORRIGE OS TÍTULOS DA PÁGINA PRINCIPAL (H1 e Breadcrumb) ===
    // (Resto do código que você já tinha, garantindo que o título H1 e o Breadcrumb sejam corrigidos)
    if (isIndexPage) {
        
        // A. Corrige o Título Principal (H1)
        const pageTitle = document.querySelector('h1'); 
        
        if (pageTitle && 
            (pageTitle.textContent.includes(TEXTO_ANTIGO) || 
             pageTitle.textContent.includes('Geral') || 
             pageTitle.textContent.includes('Painel'))
        ) {
            pageTitle.textContent = NOVO_TEXTO;
            console.log('Título principal renomeado para Painel.');
        }
        
        // B. Corrige o Breadcrumb (Caminho de navegação)
        const breadcrumbItems = document.querySelectorAll('.breadcrumb-item');
        
        breadcrumbItems.forEach(item => {
            const itemText = item.textContent.trim();
            
            if (itemText.includes(TEXTO_ANTIGO) || itemText.includes('Geral') || itemText.includes('Painel')) {
                
                if (item.querySelector('a')) {
                    item.querySelector('a').textContent = NOVO_TEXTO;
                } else {
                    item.textContent = NOVO_TEXTO;
                }
                console.log('Item do Breadcrumb corrigido para Painel.');
            }
        });
    }

    // === 3. IMPLEMENTAÇÃO DO AVATAR VIA JAVASCRIPT ===
    const avatarImage = document.querySelector('.user-panel .image img');

    if (avatarImage) {
        avatarImage.src = "/api/v1/avatar/me/"; 
        console.log('Avatar do usuário alterado via JS.');
        
        avatarImage.removeAttribute('srcset');
    }
    
}, 500);