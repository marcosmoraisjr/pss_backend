# app_auth/tests/test_route_discovery.py

from django.test import TestCase
from app_auth import urls as app_auth_urls # Importa o seu arquivo de rotas
import inspect

class RouteDiscoveryTest(TestCase):
    """
    Testa e lista todas as rotas definidas em app_auth/urls.py
    """
    
    # Função auxiliar para extrair o nome da View, mesmo com decoração de Swagger/DRF
    def _get_view_name(self, callback):
        # Tenta desempacotar o wrapper do swagger_auto_schema ou de .as_view()
        if hasattr(callback, '__wrapped__'):
            callback = callback.__wrapped__
        try:
            # Tenta pegar o nome da classe da view (para ClassBasedView.as_view())
            return callback.cls.__name__
        except AttributeError:
            # Tenta pegar o nome da função ou da classe
            return getattr(callback, '__name__', str(callback))
        except Exception:
            # Fallback
            return str(callback)

    def test_list_all_auth_routes(self):
        """Lista e verifica as rotas essenciais."""
        
        # Obtém a lista de padrões de URL do módulo app_auth.urls
        patterns = app_auth_urls.urlpatterns
        
        available_routes = []
        
        print("\n" + "="*80)
        print(f"ROTAS DESCOBERTAS NO app_auth/urls.py (Prefixos globais não inclusos):")
        print("="*80)
        print(f"| {'NAME':<20} | {'PATH':<30} | {'VIEW/CLASS':<20} |")
        print("|" + "-"*22 + "|" + "-"*32 + "|" + "-"*22 + "|")
        
        # Itera sobre os padrões e extrai as informações
        for pattern in patterns:
            # Garante que é uma rota final e não um include (no app_auth.urls não tem includes)
            if hasattr(pattern, 'pattern') and hasattr(pattern, 'callback'):
                route_path = str(pattern.pattern).replace('^', '').replace('$', '')
                view_name = self._get_view_name(pattern.callback)
                route_name = pattern.name if pattern.name else "N/A"
                
                print(f"| {route_name:<20} | {route_path:<30} | {view_name:<20} |")
                available_routes.append(route_name)
        
        print("="*80)
        
        # VERIFICAÇÃO: Garante que as rotas essenciais estão presentes
        expected_names = [
            "token_obtain_pair", # /login/
            "register",          # /register/
            "token_refresh",     # /token/refresh/
            "token_verify",      # /token/verify/
            "token_blacklist",   # /logout/ (se o token_blacklist estiver ativado)
        ]
        
        missing_routes = [name for name in expected_names if name not in available_routes]
        
        # O teste falhará se rotas essenciais estiverem faltando, ajudando na depuração.
        self.assertEqual(len(missing_routes), 0, 
                         f"As seguintes rotas essenciais estão faltando em app_auth.urls: {missing_routes}. "
                         "Verifique o código ou a configuração do token_blacklist.")
        
        # Mensagem de sucesso visível
        print("VERIFICAÇÃO COMPLETA: As rotas essenciais foram encontradas com sucesso.")