# 📂 APP_ESTRUTURA_MODELO.md

## Estrutura Recomendada para Projetos Django de Vendas (Apps por Domínio)

Este documento apresenta uma arquitetura profissional para projetos Django baseada em **Apps por Domínio**, seguindo práticas adotadas por equipes experientes para sistemas de vendas, ERP, CRM e e-commerce.

---

## 🧩 1. Visão Geral — Apps por Domínio
Cada app representa **uma área funcional inteira**, não apenas uma tabela isolada.

| App (Domínio) | Responsabilidades |
|---------------|-------------------|
| `app_vendas` | Pedidos, Orçamentos, Itens, Fluxo de Vendas, Relatórios |
| `app_produtos` | Produtos, Categorias, Estoque |
| `app_clientes` | Clientes, Endereços, Contatos |
| `app_usuarios` | Autenticação, Perfis, Permissões |
| `projeto_vendas` (raiz) | Configurações globais, roteamento, templates e assets compartilhados |

---

# 📂 2. Estrutura Completa do Projeto (Árvore de Arquivos)

```text
📂 projeto_vendas
├── 📂 app_vendas
│   ├── 📂 models
│   │   ├── 📄 pedido.py
│   │   ├── 📄 item_pedido.py
│   │   ├── 📄 orcamento.py
│   │   ├── 📄 item_orcamento.py
│   │   └── 📄 __init__.py
│   ├── 📂 views
│   │   ├── 📄 pedido_views.py
│   │   ├── 📄 orcamento_views.py
│   │   ├── 📄 relatorio_views.py
│   │   └── 📄 __init__.py
│   ├── 📂 templates
│   │   ├── 📂 vendas
│   │   │   ├── 📄 pedidos_lista.html
│   │   │   ├── 📄 pedidos_detalhe.html
│   │   │   ├── 📄 orcamentos_lista.html
│   │   │   └── 📄 orcamentos_detalhe.html
│   ├── 📄 urls.py
│   ├── 📄 serializers.py
│   ├── 📄 admin.py
│   └── 📂 tests
│       ├── 📄 test_pedidos.py
│       ├── 📄 test_orcamentos.py
│       └── 📄 test_relatorios.py
│
├── 📂 app_produtos
│   ├── 📂 models
│   │   ├── 📄 produto.py
│   │   ├── 📄 categoria.py
│   │   └── 📄 __init__.py
│   ├── 📂 views
│   │   ├── 📄 produto_views.py
│   │   └── 📄 __init__.py
│   ├── 📂 templates
│   │   ├── 📂 produtos
│   │   │   ├── 📄 lista.html
│   │   │   └── 📄 detalhe.html
│   ├── 📄 urls.py
│   ├── 📄 admin.py
│   └── 📂 tests
│       └── 📄 test_produtos.py
│
├── 📂 app_clientes
│   ├── 📂 models
│   │   ├── 📄 cliente.py
│   │   ├── 📄 endereco.py
│   │   └── 📄 __init__.py
│   ├── 📂 views
│   │   ├── 📄 cliente_views.py
│   │   └── 📄 __init__.py
│   ├── 📂 templates
│   │   ├── 📂 clientes
│   │   │   ├── 📄 lista.html
│   │   │   └── 📄 detalhe.html
│   ├── 📄 urls.py
│   ├── 📄 admin.py
│   └── 📂 tests
│       └── 📄 test_clientes.py
│
├── 📂 app_usuarios
│   ├── 📂 models
│   │   ├── 📄 usuario.py
│   │   ├── 📄 perfil.py
│   │   └── 📄 __init__.py
│   ├── 📂 views
│   │   ├── 📄 usuario_views.py
│   │   └── 📄 __init__.py
│   ├── 📂 templates
│   │   ├── 📂 usuarios
│   │   │   ├── 📄 login.html
│   │   │   ├── 📄 cadastro.html
│   │   │   └── 📄 perfil.html
│   ├── 📄 urls.py
│   ├── 📄 admin.py
│   └── 📂 tests
│       └── 📄 test_usuarios.py
│
├── 📂 projeto_vendas (raiz)
│   ├── 📄 settings.py
│   ├── 📄 urls.py
│   ├── 📄 wsgi.py
│   ├── 📄 asgi.py
│   ├── 📂 static
│   │   └── ...
│   ├── 📂 templates
│   │   └── 📄 base.html
│   └── 📂 tests
│       └── 📄 test_integracao.py
```

---

# 📘 3. Explicação Didática

## ✔ Apps por domínio
Cada app representa uma área funcional completa (como Vendas, Produtos, Clientes).

## ✔ Models separados por entidade
Melhora organização e manutenção.

## ✔ Views organizadas por contexto
Evita arquivos gigantes e facilita testes.

## ✔ Templates por domínio
Evita conflitos entre nomes iguais.

## ✔ Testes organizados por app
Facilita CI/CD.

## ✔ Projeto raiz simples
Contém:
- Configurações
- Roteamento global
- Templates base
- Arquivos estáticos globais

---

# 🎯 4. Benefícios

- Escalabilidade
- Modularidade
- Manutenção facilitada
- Permite equipes trabalharem em paralelo
- Testabilidade ideal

---

# 📚 5. Fontes e Referências

- https://www.geeksforgeeks.org/python/best-practice-for-django-project-working-directory-structure/
- https://www.hostinger.com/tutorials/django-best-practices
- https://dev.to/msnmongare/django-best-practices-and-tips-for-writing-better-code-1f1m
