// Aguarda 500ms para garantir que o Jazzmin terminou de manipular o DOM.
setTimeout(function() {
    const isIndexPage = window.location.pathname === '/admin/';

    // === 1. CORRIGE O TEXTO NA SIDEBAR (Solução que já funcionava e é global) ===
    const firstMenuItem = document.querySelector('.nav-sidebar > .nav-item:first-child a');
    
    if (firstMenuItem) {
        const dashboardTextSidebar = firstMenuItem.querySelector('p');
        
        if (dashboardTextSidebar && dashboardTextSidebar.textContent.trim() === 'Dashboard') {
            dashboardTextSidebar.textContent = 'Painel de Controle';
            console.log('Sidebar renomeada para Painel de Controle.');
        }
    }
    
    // === 2. CORRIGE O TÍTULO PRINCIPAL E BREADCRUMB (APENAS NA PÁGINA INDEX) ===
    if (isIndexPage) {
        
        // A. Corrige o Título Principal (H1)
        const pageTitle = document.querySelector('h1.text-truncate');
        // Verifica se o texto é "Dashboard" antes de mudar
        if (pageTitle && pageTitle.textContent.trim() === 'Dashboard') {
            pageTitle.textContent = 'Painel de Controle';
            console.log('Título principal renomeado para Painel de Controle.');
        }
        
        // B. Corrige o Breadcrumb
        // Procura o item ativo (o último) no breadcrumb, que é o "Dashboard".
        const breadcrumbActive = document.querySelector('.breadcrumb-item.active');
        // Verifica se o texto é "Dashboard" antes de mudar
        if (breadcrumbActive && breadcrumbActive.textContent.trim() === 'Dashboard') {
            breadcrumbActive.textContent = 'Painel de Controle';
            console.log('Breadcrumb renomeado para Painel de Controle.');
        }
    }

    // === 3. IMPLEMENTAÇÃO DO AVATAR VIA JAVASCRIPT ===
    // Procura pela imagem de avatar do usuário na sidebar
    const avatarImage = document.querySelector('.user-panel .image img');

    // Se o elemento de imagem for encontrado
    if (avatarImage) {
        // Altera o atributo 'src' para o seu endpoint de avatar
        // Nota: Substitua 'SUA_URL_BASE' pelo prefixo da sua API (se necessário)
        avatarImage.src = "/api/v1/avatar/me/"; 
        console.log('Avatar do usuário alterado via JS.');
        
        // Opcional: Remove a URL padrão do Django/Jazzmin que pode estar no gravatar
        avatarImage.removeAttribute('srcset');
    }
    
}, 500);