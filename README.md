# Bem-vindo ao 🍀**Porto Seguro da Sorte**

O Porto Seguro da Sorte é uma plataforma digital voltada para a organização e participação em rifas online, oferecendo uma experiência prática e segura tanto para quem cria quanto para quem participa. Com integração via WhatsApp, o sistema permite o gerenciamento completo das rifas, desde a criação até o sorteio, com notificações automáticas, controle de pagamentos e emissão de comprovantes. A navegação é intuitiva, com foco na acessibilidade e na transparência dos processos.

## ℹ️ Importante 

ESTE README É ATUALIZADO AUTOMATICAMENTE A CADA COMMIT NA MAIN 

```
Repositório..........: Portifólio
Sistema..............: Porto Seguro da Sorte
Versão...............: 54 (AUTO-INCREMENTO)
Data de Atualização..: 15/01/2026 14:40:22
Responsável..........: Marcos Morais
```
## 👥 Participantes

<table style='width:100%'>
<thead><tr><th style='text-align:left'>Nome</th><th style='text-align:left'>Função</th><th style='text-align:left'>Contato</th></tr></thead>
<tbody>
<tr><td>MARCOS MORAIS DE SOUSA            </td><td>Gerente de Projetos                       </td><td><a href='https://www.linkedin.com/in/marcosmoraisjr/'>LinkedIn</a> | <a href='mailto:mmstec@gmail.com'>Email</a></td></tr>
<tr><td>VINICIUS ANDRADE                  </td><td>Full Stack Web Developer/Líder Técnico    </td><td><a href='https://www.linkedin.com/in/andrade787/'   >LinkedIn</a> | <a href='mailto:vinigta30@gmail.com'>Email</a></td></tr>
<tr><td>DIMITRI M. REIS DE SOUSA          </td><td>Full Stack Web Developer                  </td><td><a href='https://www.linkedin.com/in/dimitrimrs/'   >LinkedIn</a> | <a href='mailto:dimitrimrs@gmail.com'>Email</a></td></tr>
</tbody>
</table>

## 🧩 Tecnologias Utilizadas

<p align='left'>
  <img src='https://img.shields.io/badge/Figma-F24E1E?logo=figma&logoColor=white' alt='Figma' />
  <img src='https://img.shields.io/badge/GitHub-100000?logo=github&logoColor=white&style=flat' alt='GitHub' />
  <img src='https://img.shields.io/badge/PostgreSQL-13+-4169E1?logo=postgresql&logoColor=white' alt='PostgreSQL' />
  <img src='https://img.shields.io/badge/Python-3.8+-3776AB?logo=python&logoColor=white' alt='Python' />
  <img src='https://img.shields.io/badge/Uvicorn-ASGI-121212?logo=fastapi&logoColor=white' alt='Uvicorn' />
  <img src='https://img.shields.io/badge/Daphne-ASGI-11B5AF?logoColor=white' alt='Daphne' />
  <img src='https://img.shields.io/badge/drf--yasg-Swagger_Integration-6DB33F?logo=swagger&logoColor=white' alt='drf-yasg' />
</p>

## 📈 Estatísticas de Contribuição

Contagem de **Commits (sem merges)** por autor do projeto, gerada automaticamente pelo `update_graph.py` a partir do comando `git shortlog -s -n --all --no-merges`.

<div align='center'>
  <img src="./imagens/grafico_commits_autores.png" alt="Gráfico de Commits por Autor" width="800"/>
</div>


---
## 📚 Sumário dos Repositórios Técnicos

> *Gerado automaticamente a partir de arquivos `.url` em `./documentos/`. 
Cada `.url` deve conter uma linha `URL=...`. 
O nome do arquivo define as colunas, ex.: `Equipe 0X - Campo Inteligente – Back-End.url`.*


| Equipe | Projeto | Descrição | Repositório |
|:-------|:--------|:----------|:------------|
| — | pss_backend | — | [pss_backend](https://github.com/marcosmoraisjr/pss_backend) |
| — | pss_frontend | — | [pss_frontend](https://github.com/marcosmoraisjr/pss_frontend) |
| — | pss_portifolio | — | [pss_portifolio](https://github.com/marcosmoraisjr/pss_portifolio) |

🔗 Consulte também: [`documentos/repositorios.md`](./documentos/repositorios.md) para a lista de links externos.

## 🌳 Estrutura dos Apps


app 
- É o projeto principal do Django.  Contém as configurações globais (settings.py), roteamento principal (urls.py), arquivos de entrada (wsgi.py, asgi.py) e integra todos os outros apps.
- Ele funciona como a orquestração central do sistema.

app_core 
- É o núcleo da aplicação. Deve conter utilitários, classes base, tratamento de erros, middlewares, configurações específicas ou lógica compartilhada entre os outros apps.

app_raffles 
- É o módulo que lida com a funcionalidade de sorteios. Deve conter os modelos, views e lógica para criar, gerenciar e participar de sorteios.

app_users 
- É o responsável por usuários. Deve estender o User padrão do Django, gerenciar perfis, autenticação, permissões e relacionamentos com outros apps.

app_orders 
- É o módulo que cuida dos pedidos. Deve conter modelos de compra, status de pedidos e histórico de transações.

app_sellers 
- É voltado para vendedores. Deve conter cadastro de vendedores, gerenciamento de produtos, comissão e relacionamento com pedidos.

app_dashboard 
- É a parte administrativa ou painel de controle. Deve reunir relatórios, estatísticas, gráficos e interfaces para gerenciar os outros módulos. 

app_reports
- É o módulo responsável pela geração de relatórios. Deve conter consultas e exportações de dados dos outros módulos, disponibilizando informações analíticas e gerenciais para o app_dashboard.

app_webhooks (opicioal)
- é o módulo responsável por receber e processar webhooks externos. Deve conter as rotas e lógica para validar, registrar e repassar eventos de serviços terceiros aos módulos da aplicação.

## 📂 Documentos

```
📂 documentos
├── 📂 0_diagramaER
│   ├── 📄 app_company_diagramaER.txt
│   ├── 📄 app_group_custom_diagramaER.txt
│   ├── 📄 app_order_payments_diagramaER.txt
│   ├── 📄 app_orders_diagramaER.txt
│   ├── 📄 app_raffles_diagramaER.txt
│   ├── 📄 app_raffles_images_diagramaER.txt
│   ├── 📄 app_raffles_sellersER.txt
│   ├── 📄 app_raffles_tickets_diagramaER.txt
│   ├── 📄 app_user_custom_diagramaER.txt
│   ├── 📄 auth_group_diagramaER.txt
│   ├── 📄 auth_group_permissions_diagramaER.txt
│   ├── 📄 auth_permission_diagramaER.txt
│   ├── 📄 auth_user_diagramaER.txt
│   ├── 📄 auth_user_groups_diagramaER.txt
│   ├── 📄 auth_user_user_permissions_diagramaER.txt
│   ├── 📄 pss_db - public.png
│   ├── 📄 token_blacklist_blacklistedtoken_diagramaER.txt
│   └── 📄 token_blacklist_outstandingtoken_diagramaER.txt
├── 📂 1_documentacao_tecnica
│   ├── 📄 PSS_ACESSO_E_CREDENCIAIS.txt
│   ├── 📄 PSS_DBML.pdf
│   ├── 📄 PSS_DBML_OPERACIONAL.md
│   ├── 📄 PSS_DBML_SEGURANCA.md
│   ├── 📄 PSS_DBML_SEGURANCA_E_OPERACIONAL.md
│   ├── 📄 PSS_MANUAL_DA_MARCA.pdf
│   ├── 📄 PSS_PADRAO_COMMIT.txt
│   ├── 📄 PSS_PLANEJAMENTO_ER.md
│   ├── 📄 PSS_REGRA_PRODUTO_RIFADO.md
│   └── 📄 PSS_TUTORIAL_REPRODUCAO_PROJETO.md
├── 📄 estrutura.txt
├── 📄 pss_backend.url
├── 📄 pss_frontend.url
├── 📄 pss_portifolio.url
└── 📄 repositorios.md
```
## 🌳 Estrutura do Repositório

```
📂 pss_backend
├── 📄 .env.example
├── 📄 .tools
├── 📂 .vscode
│   └── 📄 settings.json
├── 📄 APP_ESTRUTURA_MODELO_ANDRADE_OLHA.md
├── 📄 Dockerfile
├── 📄 README.md
├── 🗂️ app
├── 📂 app_audit
│   ├── 🗂️ migrations
│   └── 📄 readme.txt
├── 📂 app_auth
│   └── 🗂️ migrations
├── 📂 app_company
│   ├── 🗂️ migrations
│   ├── 📂 templates
│   │   └── 📂 app_company
│   │       ├── 📄 company_detail.html
│   │       └── 📄 company_form.html
│   ├── 🗂️ tests
│   └── 📄 tests.py_
├── 📂 app_core
│   ├── 🗂️ errors
│   ├── 📂 management
│   │   └── 🗂️ commands
│   └── 🗂️ migrations
├── 📂 app_dashboard
│   ├── 🗂️ migrations
│   ├── 📂 static
│   │   └── 📂 app_dashboard
│   │       └── 📂 js
│   │           ├── 📄 dashboard-main.js
│   │           ├── 📄 kpi-active-raffles.js
│   │           └── 📄 kpi-finished-raffles.js
│   └── 📂 templates
│       └── 📂 app_dashboard
│           ├── 📄 dashboard1.html
│           └── 📄 dashboard2.html
├── 📂 app_metrics
│   └── 🗂️ migrations
├── 📂 app_orders
│   ├── 🗂️ migrations
│   ├── 🗂️ models
│   └── 🗂️ services
├── 📂 app_pagarme
│   └── 🗂️ migrations
├── 📂 app_raffles
│   ├── 🗂️ migrations
│   ├── 🗂️ models
│   ├── 🗂️ services
│   ├── 📂 static
│   │   └── 📂 app_raffles
│   │       └── 📂 js
│   │           ├── 📄 raffle_digits_autofill.js
│   │           └── 📄 raffle_ticket_price_mask.js
│   └── 🗂️ templates
├── 📂 app_users
│   ├── 📄 lista de gupos.txt
│   ├── 🗂️ migrations
│   ├── 📂 templates
│   │   └── 📂 app_users
│   │       └── 📄 suporte_form.html
│   ├── 📄 testes.txt
│   ├── 🗂️ tests
│   └── 📄 tests.py_
├── 📂 backups
│   ├── 📄 BKP_2011-11-23_11H07_UTF8
│   └── 📄 BKP_2011-11-23_16H04_UTF8
├── 📄 db.sqlite3
├── 📂 documentos
│   ├── 📂 0_diagramaER
│   │   ├── 📄 app_company_diagramaER.txt
│   │   ├── 📄 app_group_custom_diagramaER.txt
│   │   ├── 📄 app_order_payments_diagramaER.txt
│   │   ├── 📄 app_orders_diagramaER.txt
│   │   ├── 📄 app_raffles_diagramaER.txt
│   │   ├── 📄 app_raffles_images_diagramaER.txt
│   │   ├── 📄 app_raffles_sellersER.txt
│   │   ├── 📄 app_raffles_tickets_diagramaER.txt
│   │   ├── 📄 app_user_custom_diagramaER.txt
│   │   ├── 📄 auth_group_diagramaER.txt
│   │   ├── 📄 auth_group_permissions_diagramaER.txt
│   │   ├── 📄 auth_permission_diagramaER.txt
│   │   ├── 📄 auth_user_diagramaER.txt
│   │   ├── 📄 auth_user_groups_diagramaER.txt
│   │   ├── 📄 auth_user_user_permissions_diagramaER.txt
│   │   ├── 📄 pss_db - public.png
│   │   ├── 📄 token_blacklist_blacklistedtoken_diagramaER.txt
│   │   └── 📄 token_blacklist_outstandingtoken_diagramaER.txt
│   ├── 📂 1_documentacao_tecnica
│   │   ├── 📄 PSS_ACESSO_E_CREDENCIAIS.txt
│   │   ├── 📄 PSS_DBML.pdf
│   │   ├── 📄 PSS_DBML_OPERACIONAL.md
│   │   ├── 📄 PSS_DBML_SEGURANCA.md
│   │   ├── 📄 PSS_DBML_SEGURANCA_E_OPERACIONAL.md
│   │   ├── 📄 PSS_MANUAL_DA_MARCA.pdf
│   │   ├── 📄 PSS_PADRAO_COMMIT.txt
│   │   ├── 📄 PSS_PLANEJAMENTO_ER.md
│   │   ├── 📄 PSS_REGRA_PRODUTO_RIFADO.md
│   │   └── 📄 PSS_TUTORIAL_REPRODUCAO_PROJETO.md
│   ├── 📄 estrutura.txt
│   ├── 📄 pss_backend.url
│   ├── 📄 pss_frontend.url
│   ├── 📄 pss_portifolio.url
│   └── 📄 repositorios.md
├── 📂 imagens
│   ├── 📄 grafico_commits_autores.png
│   └── 📄 grafico_loc_extensoes.png
├── 📂 media
│   └── 📂 raffles
│       └── 📂 2025
│           └── 📂 12
│               ├── 📂 05
│               │   └── 📄 fiatpulse.png
│               ├── 📂 08
│               │   ├── 📄 fiatpulse.png
│               │   ├── 📄 fiatpulse_50mfYpx.png
│               │   ├── 📄 fiatpulse_6Skqls5.png
│               │   ├── 📄 fiatpulse_7Knpsq5.png
│               │   ├── 📄 fiatpulse_E6TimPO.png
│               │   ├── 📄 fiatpulse_G29LMoR.png
│               │   ├── 📄 fiatpulse_MQcYAiD.png
│               │   ├── 📄 raffle_d31_9c5_01.png
│               │   ├── 📄 raffle_d31_9c5_02.png
│               │   ├── 📄 raffle_d31_9c5_03.png
│               │   ├── 📄 raffle_d31_9c5_04.png
│               │   └── 📂 raffles
│               │       └── 📂 2025
│               │           └── 📂 12
│               │               └── 📂 08
│               │                   ├── 📄 raffle_d3164729-0a45-4c2f-988a-654e096a39c5_01.png
│               │                   ├── 📄 raffle_d31_9c5_01_A3iqimL.png
│               │                   └── 📂 raffles
│               │                       └── 📂 2025
│               │                           └── 📂 12
│               │                               └── 📂 08
│               │                                   ├── 📄 raffle_d3164729-0a45-4c2f-988a-_izC5Cdh.png
│               │                                   ├── 📄 raffle_d31_9c5_01.png
│               │                                   ├── 📄 raffle_d31_9c5_02.png
│               │                                   └── 📂 raffles
│               │                                       └── 📂 2025
│               │                                           └── 📂 12
│               │                                               └── 📂 08
│               │                                                   ├── 📄 raffle_d3164_6bAD8he.png
│               │                                                   ├── 📄 raffle_d3164_bCap25e.png
│               │                                                   ├── 📄 raffle_d31_9_uyExXY9.png
│               │                                                   └── 📄 raffle_d31_9c5_03.png
│               ├── 📂 09
│               │   └── 📄 raffle_88a_519_01.png
│               └── 📂 19
│                   ├── 📄 raffle_910_5c3_01.png
│                   ├── 📄 tesla.jpg
│                   ├── 📄 tesla_1Llzfqk.jpg
│                   ├── 📄 tesla_DXWr0q2.jpg
│                   └── 📄 tesla_DbsXLim.jpg
├── 📂 raffles
│   └── 📂 2025
│       └── 📂 12
│           └── 📂 05
│               └── 📄 fiatpulse.png
├── 📄 report_test.txt
├── 📄 requirements.txt
├── 📂 static
│   ├── 📂 admin
│   │   └── 📂 js
│   │       └── 📄 raffle_ticket_price_mask.js
│   ├── 📂 app_raffles
│   │   ├── 📄 raffle_price_mask.js
│   │   └── 📄 raffle_suggest.js
│   ├── 📂 bg
│   │   ├── 📄 bg1.png
│   │   ├── 📄 bg2.png
│   │   ├── 📄 bg3.png
│   │   ├── 📄 bg4.png
│   │   ├── 📄 bg5.png
│   │   ├── 📄 bg6.png
│   │   ├── 📄 bg7.png
│   │   └── 📄 bg8.png
│   ├── 📂 css
│   │   ├── 📄 custom_fonts.css
│   │   ├── 📄 jazzmin_custom.css
│   │   └── 📄 jazzmin_login.css
│   ├── 📂 img
│   │   ├── 📄 avatar_default.png
│   │   ├── 📄 default_avatar.png
│   │   ├── 📄 logoapp.ico
│   │   └── 📄 logoapp.png
│   └── 📂 js
│       └── 📄 sidebar.js
├── 📂 staticfiles
│   ├── 📂 admin
│   │   ├── 📂 css
│   │   │   ├── 📄 autocomplete.css
│   │   │   ├── 📄 base.css
│   │   │   ├── 📄 changelists.css
│   │   │   ├── 📄 dark_mode.css
│   │   │   ├── 📄 dashboard.css
│   │   │   ├── 📄 forms.css
│   │   │   ├── 📄 login.css
│   │   │   ├── 📄 nav_sidebar.css
│   │   │   ├── 📄 responsive.css
│   │   │   ├── 📄 responsive_rtl.css
│   │   │   ├── 📄 rtl.css
│   │   │   ├── 📄 unusable_password_field.css
│   │   │   ├── 📂 vendor
│   │   │   │   └── 📂 select2
│   │   │   │       ├── 📄 LICENSE-SELECT2.md
│   │   │   │       ├── 📄 select2.css
│   │   │   │       └── 📄 select2.min.css
│   │   │   └── 📄 widgets.css
│   │   ├── 📂 img
│   │   │   ├── 📄 LICENSE
│   │   │   ├── 📄 README.txt
│   │   │   ├── 📄 calendar-icons.svg
│   │   │   ├── 📂 gis
│   │   │   │   ├── 📄 move_vertex_off.svg
│   │   │   │   └── 📄 move_vertex_on.svg
│   │   │   ├── 📄 icon-addlink.svg
│   │   │   ├── 📄 icon-alert.svg
│   │   │   ├── 📄 icon-calendar.svg
│   │   │   ├── 📄 icon-changelink.svg
│   │   │   ├── 📄 icon-clock.svg
│   │   │   ├── 📄 icon-deletelink.svg
│   │   │   ├── 📄 icon-hidelink.svg
│   │   │   ├── 📄 icon-no.svg
│   │   │   ├── 📄 icon-unknown-alt.svg
│   │   │   ├── 📄 icon-unknown.svg
│   │   │   ├── 📄 icon-viewlink.svg
│   │   │   ├── 📄 icon-yes.svg
│   │   │   ├── 📄 inline-delete.svg
│   │   │   ├── 📄 search.svg
│   │   │   ├── 📄 selector-icons.svg
│   │   │   ├── 📄 sorting-icons.svg
│   │   │   ├── 📄 tooltag-add.svg
│   │   │   └── 📄 tooltag-arrowright.svg
│   │   └── 📂 js
│   │       ├── 📄 SelectBox.js
│   │       ├── 📄 SelectFilter2.js
│   │       ├── 📄 actions.js
│   │       ├── 📂 admin
│   │       │   ├── 📄 DateTimeShortcuts.js
│   │       │   └── 📄 RelatedObjectLookups.js
│   │       ├── 📄 autocomplete.js
│   │       ├── 📄 calendar.js
│   │       ├── 📄 cancel.js
│   │       ├── 📄 change_form.js
│   │       ├── 📄 collapse.js
│   │       ├── 📄 core.js
│   │       ├── 📄 filters.js
│   │       ├── 📄 inlines.js
│   │       ├── 📄 jquery.init.js
│   │       ├── 📄 nav_sidebar.js
│   │       ├── 📄 popup_response.js
│   │       ├── 📄 prepopulate.js
│   │       ├── 📄 prepopulate_init.js
│   │       ├── 📄 raffle_ticket_price_mask.js
│   │       ├── 📄 theme.js
│   │       ├── 📄 unusable_password_field.js
│   │       ├── 📄 urlify.js
│   │       └── 📂 vendor
│   │           ├── 📂 jquery
│   │           │   ├── 📄 LICENSE.txt
│   │           │   ├── 📄 jquery.js
│   │           │   └── 📄 jquery.min.js
│   │           ├── 📂 select2
│   │           │   ├── 📄 LICENSE.md
│   │           │   ├── 📂 i18n
│   │           │   │   ├── 📄 af.js
│   │           │   │   ├── 📄 ar.js
│   │           │   │   ├── 📄 az.js
│   │           │   │   ├── 📄 bg.js
│   │           │   │   ├── 📄 bn.js
│   │           │   │   ├── 📄 bs.js
│   │           │   │   ├── 📄 ca.js
│   │           │   │   ├── 📄 cs.js
│   │           │   │   ├── 📄 da.js
│   │           │   │   ├── 📄 de.js
│   │           │   │   ├── 📄 dsb.js
│   │           │   │   ├── 📄 el.js
│   │           │   │   ├── 📄 en.js
│   │           │   │   ├── 📄 es.js
│   │           │   │   ├── 📄 et.js
│   │           │   │   ├── 📄 eu.js
│   │           │   │   ├── 📄 fa.js
│   │           │   │   ├── 📄 fi.js
│   │           │   │   ├── 📄 fr.js
│   │           │   │   ├── 📄 gl.js
│   │           │   │   ├── 📄 he.js
│   │           │   │   ├── 📄 hi.js
│   │           │   │   ├── 📄 hr.js
│   │           │   │   ├── 📄 hsb.js
│   │           │   │   ├── 📄 hu.js
│   │           │   │   ├── 📄 hy.js
│   │           │   │   ├── 📄 id.js
│   │           │   │   ├── 📄 is.js
│   │           │   │   ├── 📄 it.js
│   │           │   │   ├── 📄 ja.js
│   │           │   │   ├── 📄 ka.js
│   │           │   │   ├── 📄 km.js
│   │           │   │   ├── 📄 ko.js
│   │           │   │   ├── 📄 lt.js
│   │           │   │   ├── 📄 lv.js
│   │           │   │   ├── 📄 mk.js
│   │           │   │   ├── 📄 ms.js
│   │           │   │   ├── 📄 nb.js
│   │           │   │   ├── 📄 ne.js
│   │           │   │   ├── 📄 nl.js
│   │           │   │   ├── 📄 pl.js
│   │           │   │   ├── 📄 ps.js
│   │           │   │   ├── 📄 pt-BR.js
│   │           │   │   ├── 📄 pt.js
│   │           │   │   ├── 📄 ro.js
│   │           │   │   ├── 📄 ru.js
│   │           │   │   ├── 📄 sk.js
│   │           │   │   ├── 📄 sl.js
│   │           │   │   ├── 📄 sq.js
│   │           │   │   ├── 📄 sr-Cyrl.js
│   │           │   │   ├── 📄 sr.js
│   │           │   │   ├── 📄 sv.js
│   │           │   │   ├── 📄 th.js
│   │           │   │   ├── 📄 tk.js
│   │           │   │   ├── 📄 tr.js
│   │           │   │   ├── 📄 uk.js
│   │           │   │   ├── 📄 vi.js
│   │           │   │   ├── 📄 zh-CN.js
│   │           │   │   └── 📄 zh-TW.js
│   │           │   ├── 📄 select2.full.js
│   │           │   └── 📄 select2.full.min.js
│   │           └── 📂 xregexp
│   │               ├── 📄 LICENSE.txt
│   │               ├── 📄 xregexp.js
│   │               └── 📄 xregexp.min.js
│   ├── 📂 app_audit
│   │   └── 📂 js
│   │       └── 📄 admin_audit_menu.js
│   ├── 📂 app_dashboard
│   │   └── 📂 js
│   │       ├── 📄 dashboard-main.js
│   │       ├── 📄 kpi-active-raffles.js
│   │       └── 📄 kpi-finished-raffles.js
│   ├── 📂 app_raffles
│   │   ├── 📂 js
│   │   │   ├── 📄 raffle_digits_autofill.js
│   │   │   └── 📄 raffle_ticket_price_mask.js
│   │   ├── 📄 raffle_price_mask.js
│   │   └── 📄 raffle_suggest.js
│   ├── 📂 bg
│   │   ├── 📄 bg1.png
│   │   ├── 📄 bg2.png
│   │   ├── 📄 bg3.png
│   │   ├── 📄 bg4.png
│   │   ├── 📄 bg5.png
│   │   ├── 📄 bg6.png
│   │   ├── 📄 bg7.png
│   │   └── 📄 bg8.png
│   ├── 📂 css
│   │   ├── 📄 custom_fonts.css
│   │   ├── 📄 jazzmin_custom.css
│   │   └── 📄 jazzmin_login.css
│   ├── 📂 drf-yasg
│   │   ├── 📄 README
│   │   ├── 📄 immutable.js
│   │   ├── 📄 immutable.min.js
│   │   ├── 📄 insQ.js
│   │   ├── 📄 insQ.min.js
│   │   ├── 📂 redoc
│   │   │   ├── 📄 LICENSE
│   │   │   ├── 📄 redoc-logo.png
│   │   │   ├── 📄 redoc.min.js
│   │   │   └── 📄 redoc.standalone.js.map
│   │   ├── 📄 redoc-init.js
│   │   ├── 📂 redoc-old
│   │   │   ├── 📄 LICENSE
│   │   │   ├── 📄 redoc.min.js
│   │   │   └── 📄 redoc.min.js.map
│   │   ├── 📄 style.css
│   │   ├── 📂 swagger-ui-dist
│   │   │   ├── 📄 LICENSE
│   │   │   ├── 📄 NOTICE
│   │   │   ├── 📄 absolute-path.js
│   │   │   ├── 📄 favicon-32x32.png
│   │   │   ├── 📄 index.css
│   │   │   ├── 📄 index.js
│   │   │   ├── 📄 oauth2-redirect.html
│   │   │   ├── 📄 swagger-initializer.js
│   │   │   ├── 📄 swagger-ui-bundle.js
│   │   │   ├── 📄 swagger-ui-bundle.js.map
│   │   │   ├── 📄 swagger-ui-es-bundle-core.js
│   │   │   ├── 📄 swagger-ui-es-bundle-core.js.map
│   │   │   ├── 📄 swagger-ui-es-bundle.js
│   │   │   ├── 📄 swagger-ui-es-bundle.js.map
│   │   │   ├── 📄 swagger-ui-standalone-preset.js
│   │   │   ├── 📄 swagger-ui-standalone-preset.js.map
│   │   │   ├── 📄 swagger-ui.css
│   │   │   ├── 📄 swagger-ui.css.map
│   │   │   └── 📄 swagger-ui.js.map
│   │   └── 📄 swagger-ui-init.js
│   ├── 📂 img
│   │   ├── 📄 avatar_default.png
│   │   ├── 📄 default_avatar.png
│   │   ├── 📄 logoapp.ico
│   │   └── 📄 logoapp.png
│   ├── 📂 jazzmin
│   │   ├── 📂 css
│   │   │   └── 📄 main.css
│   │   ├── 📂 img
│   │   │   ├── 📄 calendar-icons.svg
│   │   │   ├── 📄 default-log.svg
│   │   │   ├── 📄 default.jpg
│   │   │   ├── 📄 icon-calendar.svg
│   │   │   ├── 📄 icon-changelink.svg
│   │   │   └── 📄 selector-icons.svg
│   │   ├── 📂 js
│   │   │   ├── 📄 change_form.js
│   │   │   ├── 📄 change_list.js
│   │   │   ├── 📄 main.js
│   │   │   ├── 📄 related-modal.js
│   │   │   └── 📄 ui-builder.js
│   │   └── 📂 plugins
│   │       └── 📂 bootstrap-show-modal
│   │           └── 📄 bootstrap-show-modal.min.js
│   ├── 📂 js
│   │   ├── 📄 seeprofile.js
│   │   └── 📄 sidebar.js
│   ├── 📄 rename_dashboard.js
│   ├── 📂 rest_framework
│   │   ├── 📂 css
│   │   │   ├── 📄 bootstrap-theme.min.css
│   │   │   ├── 📄 bootstrap-theme.min.css.map
│   │   │   ├── 📄 bootstrap-tweaks.css
│   │   │   ├── 📄 bootstrap.min.css
│   │   │   ├── 📄 bootstrap.min.css.map
│   │   │   ├── 📄 default.css
│   │   │   ├── 📄 font-awesome-4.0.3.css
│   │   │   └── 📄 prettify.css
│   │   ├── 📂 docs
│   │   │   ├── 📂 css
│   │   │   │   ├── 📄 base.css
│   │   │   │   ├── 📄 highlight.css
│   │   │   │   └── 📄 jquery.json-view.min.css
│   │   │   ├── 📂 img
│   │   │   │   ├── 📄 favicon.ico
│   │   │   │   └── 📄 grid.png
│   │   │   └── 📂 js
│   │   │       ├── 📄 api.js
│   │   │       ├── 📄 highlight.pack.js
│   │   │       └── 📄 jquery.json-view.min.js
│   │   ├── 📂 fonts
│   │   │   ├── 📄 fontawesome-webfont.eot
│   │   │   ├── 📄 fontawesome-webfont.svg
│   │   │   ├── 📄 fontawesome-webfont.ttf
│   │   │   ├── 📄 fontawesome-webfont.woff
│   │   │   ├── 📄 glyphicons-halflings-regular.eot
│   │   │   ├── 📄 glyphicons-halflings-regular.svg
│   │   │   ├── 📄 glyphicons-halflings-regular.ttf
│   │   │   ├── 📄 glyphicons-halflings-regular.woff
│   │   │   └── 📄 glyphicons-halflings-regular.woff2
│   │   ├── 📂 img
│   │   │   ├── 📄 glyphicons-halflings-white.png
│   │   │   ├── 📄 glyphicons-halflings.png
│   │   │   └── 📄 grid.png
│   │   └── 📂 js
│   │       ├── 📄 ajax-form.js
│   │       ├── 📄 bootstrap.min.js
│   │       ├── 📄 coreapi-0.1.1.js
│   │       ├── 📄 csrf.js
│   │       ├── 📄 default.js
│   │       ├── 📄 jquery-3.7.1.min.js
│   │       ├── 📄 load-ajax-form.js
│   │       └── 📄 prettify-min.js
│   └── 📂 vendor
│       ├── 📂 adminlte
│       │   ├── 📂 css
│       │   │   ├── 📄 adminlte.min.css
│       │   │   └── 📄 adminlte.min.css.map
│       │   ├── 📂 img
│       │   │   ├── 📄 AdminLTELogo.png
│       │   │   ├── 📄 icons.png
│       │   │   └── 📄 user2-160x160.jpg
│       │   └── 📂 js
│       │       ├── 📄 adminlte.min.js
│       │       └── 📄 adminlte.min.js.map
│       ├── 📂 bootstrap
│       │   └── 📂 js
│       │       ├── 📄 bootstrap.min.js
│       │       └── 📄 bootstrap.min.js.map
│       ├── 📂 bootswatch
│       │   ├── 📂 cerulean
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 cosmo
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 cyborg
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 darkly
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 default
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 flatly
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 journal
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 litera
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 lumen
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 lux
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 materia
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 minty
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 pulse
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 sandstone
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 simplex
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 sketchy
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 slate
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 solar
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 spacelab
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 superhero
│       │   │   └── 📄 bootstrap.min.css
│       │   ├── 📂 united
│       │   │   └── 📄 bootstrap.min.css
│       │   └── 📂 yeti
│       │       └── 📄 bootstrap.min.css
│       ├── 📂 fontawesome-free
│       │   ├── 📂 css
│       │   │   └── 📄 all.min.css
│       │   └── 📂 webfonts
│       │       ├── 📄 fa-brands-400.ttf
│       │       ├── 📄 fa-brands-400.woff2
│       │       ├── 📄 fa-regular-400.ttf
│       │       ├── 📄 fa-regular-400.woff2
│       │       ├── 📄 fa-solid-900.ttf
│       │       ├── 📄 fa-solid-900.woff2
│       │       ├── 📄 fa-v4compatibility.ttf
│       │       └── 📄 fa-v4compatibility.woff2
│       └── 📂 select2
│           ├── 📂 css
│           │   └── 📄 select2.min.css
│           └── 📂 js
│               └── 📄 select2.min.js
├── 📂 templates
│   ├── 📄 401.html
│   ├── 📄 403.html
│   ├── 📄 404.html
│   ├── 📄 500.html
│   ├── 📄 502.html
│   ├── 📄 503.html
│   ├── 📂 admin
│   │   ├── 📄 login.html
│   │   └── 📄 password_reset_link.html
│   └── 📂 registration
│       ├── 📄 logged_out.html
│       ├── 📄 password_reset_complete.html
│       ├── 📄 password_reset_confirm.html
│       ├── 📄 password_reset_done.html
│       ├── 📄 password_reset_email.html
│       ├── 📄 password_reset_email.txt
│       └── 📄 password_reset_form.html
├── 📄 test_results_app_raffles.txt
├── 📄 test_results_app_users.txt
├── 📄 testes.txt
└── 📄 versao.txt
```
## 🖼️ Imagens do Projeto

Aqui estão **1** telas do **Porto Seguro da Sorte** contidas na pasta `imagens/`:

| Demonstração | Demonstração |
|---|---|
| **Tela 1**<br><img src="./imagens/grafico_loc_extensoes.png" alt="Tela 1" width="400"/> |   |

---
## 📜 Licença

Este projeto está licenciado sob os termos do arquivo [LICENSE](./documentos/LICENSE).

## 🤝 Agradecimentos

Contribuições, sugestões e feedbacks são muito bem-vindos! Caso tenha algum comentário ou queira contribuir com o projeto, sinta-se à vontade para abrir uma issue ou enviar um pull request.

--- 

Desenvolvido com ❤️ pela equipe de [Marcos Morais](https://www.linkedin.com/in/marcosmoraisjr/) 

