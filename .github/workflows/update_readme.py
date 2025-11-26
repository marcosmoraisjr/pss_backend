# .github/workflows/update_readme.py

import os
import re
import sys # NOVO: Importado para usar sys.executable e sys.stderr
import subprocess # NOVO: Importado para executar o script de gráfico
from datetime import datetime
import pytz
from PIL import Image

# Caminho base: raiz do repositório
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

# ===== Configuração do destino =====
README_DIR = os.getenv("README_OUTPUT_DIR", BASE_DIR)
os.makedirs(README_DIR, exist_ok=True)

README_FILE = os.path.join(README_DIR, "README.md")
VERSAO_FILE = os.path.join(README_DIR, "versao.txt")

DOCS_DIR = os.path.join(BASE_DIR, "documentos")
os.makedirs(DOCS_DIR, exist_ok=True)

IMAGENS_DIR = os.path.join(BASE_DIR, "imagens")
IMAGEM_EXTENSOES = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".bmp", ".tiff"}

DOCS_REPOS_FILE = os.path.join(DOCS_DIR, "repositorios.md")
# NOVO ARQUIVO DE ESTRUTURA
ESTRUTURA_APPS_FILE = os.path.join(DOCS_DIR, "estrutura.txt")

# LIMITE MÁXIMO DE LARGURA PARA REDIMENSIONAMENTO (800px)
MAX_LARGURA = 800

# Extensões e diretórios que devem ser ocultados na árvore
OCULTA_EXT = {".yml", ".py", ".git", ".webp"}
OCULTA_DIR = {
    ".git",
    ".github",
    ".gitignore",
    ".env",
    ".env.local",
    "Facebook",
    "Instagram",
    "Linkedin",
    "Twitter",
    "cache",
}

FUSO_HORARIO_BRASIL = pytz.timezone("America/Sao_Paulo")

# Variável para o nome do arquivo do gráfico gerado
NOME_ARQ_GRAFICO_LOC = "grafico_loc_extensoes.png"

# -------------------- Versão --------------------
def ler_versao():
    if not os.path.exists(VERSAO_FILE):
        return None
    try:
        with open(VERSAO_FILE, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    except (ValueError, OSError):
        return None

def salvar_versao(valor: int) -> int:
    with open(VERSAO_FILE, "w", encoding="utf-8") as f:
        f.write(str(valor))
    return valor

def obter_data_hora_brasilia() -> str:
    agora = datetime.now(FUSO_HORARIO_BRASIL)
    return agora.strftime("%d/%m/%Y %H:%M:%S")

# -------------------- Processamento de Imagens --------------------
def redimensionar_imagem_se_necessario(caminho_imagem: str, max_largura: int):
    """
    Redimensiona a imagem se sua largura for maior que max_largura,
    mantendo a proporção original. Substitui o arquivo original.
    """
    try:
        with Image.open(caminho_imagem) as img:
            largura, altura = img.size
            
            if largura > max_largura:
                nova_altura = int((max_largura / largura) * altura)
                nova_dimensao = (max_largura, nova_altura)
                
                img = img.resize(nova_dimensao, Image.Resampling.LANCZOS)
                
                # Salvando com qualidade e otimização
                img.save(caminho_imagem, quality=90, optimize=True)

                print(f"Redimensionado: {os.path.basename(caminho_imagem)} de {largura}px para {max_largura}px.")
                return True
    except FileNotFoundError:
        print(f"Erro: Arquivo não encontrado em {caminho_imagem}")
    except Exception as e:
        print(f"Erro ao processar a imagem {os.path.basename(caminho_imagem)}: {e}")
    return False

def coletar_imagens(path_dir: str) -> list[str]:
    """
    Lista todos os arquivos de imagem na pasta 'imagens/', ignorando arquivos ocultos,
    e redimensiona-os se necessário.
    """
    if not os.path.exists(path_dir) or not os.path.isdir(path_dir):
        return []

    imagens = []
    try:
        for item in os.listdir(path_dir):
            # Filtro: Ignora arquivos ocultos ou de cache do sistema (começam com '.')
            if item.startswith('.'):
                continue
            
            caminho_item = os.path.join(path_dir, item)
            
            if os.path.isfile(caminho_item):
                ext = os.path.splitext(item)[1].lower()
                
                if ext in IMAGEM_EXTENSOES:
                    redimensionar_imagem_se_necessario(caminho_item, MAX_LARGURA)
                    imagens.append(item)
                    
    except (FileNotFoundError, PermissionError):
        pass

    return sorted(imagens)

def montar_tabela_imagens(imagens: list[str]) -> str:
    """
    Gera a seção de demonstração em formato de tabela (2 colunas) para o README.md.
    """
    # Filtra o arquivo do gráfico, pois ele já tem sua seção própria
    imagens_filtradas = [img for img in imagens if img != NOME_ARQ_GRAFICO_LOC]

    if not imagens_filtradas:
        return ""

    linhas = []
    num_imagens = len(imagens_filtradas)
    
    linhas.append("## 🖼️ Imagens do Projeto\n")
    linhas.append(f"Aqui estão **{num_imagens}** telas do **Porto Seguro da Sorte** contidas na pasta `imagens/`:\n")

    colunas = 2
    
    # 1. CABEÇALHO DA TABELA
    cabecalho_descritivo = ["Demonstração"] * colunas
    linhas.append(f"| {' | '.join(cabecalho_descritivo)} |")
    
    # 2. SEPARADOR DO CABEÇALHO
    linhas.append(f"|{'---|' * colunas}")

    # Itera sobre a lista de 2 em 2
    for i in range(0, num_imagens, colunas):
        row_imagens = imagens_filtradas[i : i + colunas]
        
        # --- LINHA ÚNICA: IMAGENS + NUMERAÇÃO (Tags <img>) ---
        img_tags = []
        for j, nome_imagem in enumerate(row_imagens):
            indice = i + j + 1
            caminho_relativo = f"./imagens/{nome_imagem}"
            
            # Formato Estável: Numeração e imagem na mesma célula
            img_tags.append(f'**Tela {indice}**<br><img src="{caminho_relativo}" alt="Tela {indice}" width="400"/>')
            
        # Preenche com colunas vazias se a última linha não for completa
        while len(img_tags) < colunas:
            img_tags.append(" ")
            
        # Adiciona a linha ao conteúdo da tabela
        linhas.append(f"| {' | '.join(img_tags)} |")
        
    linhas.append("\n---\n") # Separador após a seção
    return "\n".join(linhas)

# -------------------- Utilitários --------------------
URL_LINE_RE = re.compile(r"^\s*URL\s*=\s*(?P<url>.+?)\s*$", re.IGNORECASE)

# ... (Funções gerar_arvore, ler_url_de_arquivo, ler_descricao_sidecar, extrair_equipe_projeto_do_nome, coletar_repositorios_de_documentos)
# Estas funções foram mantidas iguais às originais para brevidade, mas devem estar no script.
def gerar_arvore(path, ignorar=None, prefixo="", is_root=True, nome_raiz=None):
    ignorar = set(ignorar) if ignorar else set()
    linhas = []

    if is_root:
        if nome_raiz is None:
            nome_raiz = os.path.basename(os.path.normpath(path)) or "."
        linhas.append(f"📂 {nome_raiz}")

    try:
        itens = sorted(os.listdir(path))
    except (FileNotFoundError, PermissionError) as e:
        return f"{prefixo}[Erro ao acessar {path}: {e}]"

    itens_filtrados = []
    for item in itens:
        if item in ignorar:
            continue
        caminho_item = os.path.join(path, item)
        if os.path.isdir(caminho_item):
            itens_filtrados.append(item)
        else:
            ext = os.path.splitext(item)[1].lower()
            if ext not in OCULTA_EXT:
                itens_filtrados.append(item)

    total = len(itens_filtrados)
    for i, item in enumerate(itens_filtrados):
        caminho_item = os.path.join(path, item)
        ultimo = i == total - 1
        ponteiro = "└── " if ultimo else "├── "

        if os.path.isdir(caminho_item):
            try:
                conteudo_dir = [
                    f
                    for f in os.listdir(caminho_item)
                    if f not in ignorar
                    and (
                        os.path.isdir(os.path.join(caminho_item, f))
                        or os.path.splitext(f)[1].lower() not in OCULTA_EXT
                    )
                ]
            except (FileNotFoundError, PermissionError):
                conteudo_dir = []

            emoji = "📂" if conteudo_dir else "🗂️"
            linhas.append(f"{prefixo}{ponteiro}{emoji} {item}")

            if conteudo_dir:
                novo_prefixo = prefixo + ("    " if ultimo else "│   ")
                subarvore = gerar_arvore(
                    caminho_item, ignorar, novo_prefixo, is_root=False
                )
                linhas.append(subarvore)
        else:
            linhas.append(f"{prefixo}{ponteiro}📄 {item}")

    return "\n".join(linhas)

def ler_url_de_arquivo(path_url: str) -> str | None:
    """Lê o conteúdo de um .url (formato InternetShortcut) e retorna o valor após 'URL='."""
    try:
        with open(path_url, "r", encoding="utf-8") as f:
            for line in f:
                m = URL_LINE_RE.match(line)
                if m:
                    return m.group("url").strip()
    except OSError:
        return None
    return None

def ler_descricao_sidecar(stem: str) -> str:
    """
    Busca descrição em arquivos 'stem.desc.md' ou 'stem.desc.txt' dentro de documentos/.
    """
    candidatos = [
        os.path.join(DOCS_DIR, f"{stem}.desc.md"),
        os.path.join(DOCS_DIR, f"{stem}.desc.txt"),
    ]
    for arq in candidatos:
        if os.path.exists(arq):
            try:
                with open(arq, "r", encoding="utf-8") as f:
                    return f.read().strip()
            except OSError:
                pass
    return ""

def extrair_equipe_projeto_do_nome(stem: str) -> tuple[str, str]:
    """
    Extrai Equipe e Projeto do nome do arquivo.
    """
    m = re.match(r"^\s*(Equipe\s+\d+)\s*[-—]\s*(.+)\s*$", stem, flags=re.IGNORECASE)
    if m:
        equipe = m.group(1).strip().title()
        projeto = m.group(2).strip()
        return (equipe, projeto)
    return ("", stem.strip())

def coletar_repositorios_de_documentos() -> list[dict]:
    """
    Vasculha 'documentos/' por arquivos .url e monta a lista de repositórios.
    """
    repos = []
    try:
        for item in sorted(os.listdir(DOCS_DIR)):
            path = os.path.join(DOCS_DIR, item)
            if not os.path.isfile(path):
                continue
            name, ext = os.path.splitext(item)
            if ext.lower() != ".url":
                continue

            url = ler_url_de_arquivo(path)
            if not url:
                continue

            equipe, projeto = extrair_equipe_projeto_do_nome(name)
            descricao = ler_descricao_sidecar(name)

            repos.append(
                {
                    "equipe": equipe,
                    "projeto": projeto,
                    "descricao": descricao,
                    "url": url,
                    "slug": name,
                }
            )
    except FileNotFoundError:
        pass

    repos.sort(key=lambda r: (r["equipe"] or "ZZZ", r["projeto"].lower()))
    return repos

def ler_estrutura_apps() -> str | None:
    """Lê e retorna o conteúdo do arquivo documentos/estrutura.txt, se existir."""
    if not os.path.exists(ESTRUTURA_APPS_FILE):
        return None
    try:
        with open(ESTRUTURA_APPS_FILE, "r", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None

# -------------------- Execução do Script de Gráfico --------------------
def executar_geracao_grafico() -> bool:
    """
    Chama o update_graph.py via subprocess.
    Retorna True se o arquivo do gráfico foi criado com sucesso.
    """
    # NOVO CAMINHO CORRIGIDO
    caminho_script_grafico = os.path.join(os.path.dirname(__file__), "update_graph.py")
    caminho_grafico_final = os.path.join(IMAGENS_DIR, NOME_ARQ_GRAFICO_LOC)

    print(f"Executando {os.path.basename(caminho_script_grafico)}...")
    
    # 1. Executa o script de gráfico
    try:
        # Passa o BASE_DIR como argumento para o update_graph.py
        resultado = subprocess.run(
            [sys.executable, caminho_script_grafico, BASE_DIR], 
            capture_output=True,
            text=True,
            check=False
        )
        print("--- Saída do update_graph.py ---")
        print(resultado.stdout)
        print("--- Erro do update_graph.py (se houver) ---")
        print(resultado.stderr, file=sys.stderr)
        
        if resultado.returncode != 0:
            print(f"Aviso: O script de gráfico falhou com código de retorno {resultado.returncode}.")
            # Se falhou, retorna False, mas verifica a existência do arquivo na próxima etapa
            # em caso de um erro não-fatal que ainda gerou o arquivo.

    except FileNotFoundError:
        print(f"Erro: O interpretador Python não foi encontrado ou o script {os.path.basename(caminho_script_grafico)} não existe.")
        return False
    except Exception as e:
        print(f"Erro ao executar o script de gráfico: {e}")
        return False
        
    # 2. Verifica se o arquivo foi criado
    if os.path.exists(caminho_grafico_final):
        # Opcional: Redimensiona o gráfico gerado se for maior que MAX_LARGURA
        redimensionar_imagem_se_necessario(caminho_grafico_final, MAX_LARGURA) 
        return True
    
    print(f"Aviso: O arquivo de gráfico não foi encontrado em {caminho_grafico_final} após a execução.")
    return False

# -------------------- Sumário (README) e página em documentos --------------------
def montar_tabela_repositorios(repos: list[dict]) -> str:
    """
    Gera markdown da seção de sumário de repositórios.
    """
    linhas = []
    linhas.append("## 📚 Sumário dos Repositórios Técnicos\n")
    linhas.append("> *Gerado automaticamente a partir de arquivos `.url` em `./documentos/`. ")
    linhas.append("Cada `.url` deve conter uma linha `URL=...`. ")
    linhas.append("O nome do arquivo define as colunas, ex.: `Equipe 0X - Campo Inteligente – Back-End.url`.*\n")
    linhas.append("")
    linhas.append("| Equipe | Projeto | Descrição | Repositório |")
    linhas.append("|:-------|:--------|:----------|:------------|")

    if not repos:
        linhas.append("| — | — | — | — |")
        return "\n".join(linhas) + "\n"

    for r in repos:
        equipe = f"**{r['equipe']}**" if r["equipe"] else "—"
        projeto = r["projeto"] if r["projeto"] else r["slug"]
        desc = (r["descricao"] or "—").replace("\n", " ").strip()
        linhas.append(f"| {equipe} | {projeto} | {desc} | [{r['slug']}]({r['url']}) |")

    linhas.append("")
    return "\n".join(linhas)

def salvar_repositorios_em_documentos(repos: list[dict], destino_md: str):
    """
    Gera 'documentos/repositorios.md' com a mesma lógica.
    """
    linhas = []
    linhas.append("# 📚 Repositórios Técnicos — Links Externos\n")
    linhas.append("_Fonte: arquivos `.url` dentro de `./documentos/`._\n")
    if not repos:
        linhas.append("> Nenhum arquivo `.url` encontrado em `./documentos/`.\n")
    else:
        for r in repos:
            equipe = (r["equipe"] + " — ") if r["equipe"] else ""
            titulo = f"{equipe}{r['projeto'] or r['slug']}"
            linhas.append(f"- **{titulo}**")
            if r["descricao"]:
                linhas.append(f"  - {r['descricao'].strip()}")
            linhas.append(f"  - Repositório: <{r['url']}>")
            linhas.append("")

    with open(destino_md, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas).rstrip() + "\n")

# -------------------- README --------------------
def atualizar_readme():
    """
    Incrementa a versão e coordena a geração do README e repositorios.md.
    """
    versao_atual = ler_versao()
    if versao_atual is None:
        nova_versao = salvar_versao(1)
    else:
        nova_versao = salvar_versao(versao_atual + 1)

    data_hora = obter_data_hora_brasilia()

    # 1) Coleta repositórios
    repos = coletar_repositorios_de_documentos()
    
    # 2) Coleta e REDIMENSIONA imagens
    imagens = coletar_imagens(IMAGENS_DIR) 

    # 3) NOVO: Lê conteúdo do estrutura.txt
    estrutura_apps_conteudo = ler_estrutura_apps()
    
    # ================== NOVO: EXECUTA GERAÇÃO DE GRÁFICO ==================
    grafico_loc_gerado = executar_geracao_grafico()
    
    # Se o gráfico foi gerado com sucesso, garante que ele esteja na lista de imagens
    if grafico_loc_gerado and NOME_ARQ_GRAFICO_LOC not in imagens:
         imagens.append(NOME_ARQ_GRAFICO_LOC)
         imagens.sort() # Reordenar
    # ======================================================================

    # 4) Gera/atualiza documentos/repositorios.md
    salvar_repositorios_em_documentos(repos, DOCS_REPOS_FILE)

    # 5) Atualiza README
    grafico_para_readme = NOME_ARQ_GRAFICO_LOC if grafico_loc_gerado else None
    gerar_readme(nova_versao, data_hora, repos, imagens, estrutura_apps_conteudo, grafico_para_readme)

def gerar_readme(versao, data_hora, repos_from_docs, imagens_from_dir, estrutura_apps_conteudo, grafico_loc_arq: str | None):
    with open(README_FILE, "w", encoding="utf-8") as readme:
        # Seção 1: Cabeçalho e Informações Básicas
        readme.write("# Bem-vindo ao 🍀**Porto Seguro da Sorte**\n\n")
        readme.write(
            "O Porto Seguro da Sorte é uma plataforma digital voltada para a organização e participação em rifas online,"
            " oferecendo uma experiência prática e segura tanto para quem cria quanto para quem participa. "
            "Com integração via WhatsApp, o sistema permite o gerenciamento completo das rifas, "
            "desde a criação até o sorteio, com notificações automáticas, controle de pagamentos e emissão de comprovantes."
            " A navegação é intuitiva, com foco na acessibilidade e na transparência dos processos.\n\n"
        )

        readme.write("## ℹ️ Importante \n\n")
        readme.write("ESTE README É ATUALIZADO AUTOMATICAMENTE A CADA COMMIT NA MAIN \n\n")
        readme.write("```\n")
        readme.write(f"Repositório..........: Portifólio\n")
        readme.write(f"Sistema..............: Porto Seguro da Sorte\n")
        readme.write(f"Versão...............: {versao} (AUTO-INCREMENTO)\n")
        readme.write(f"Data de Atualização..: {data_hora}\n")
        readme.write(f"Responsável..........: Marcos Morais\n")
        readme.write("```\n")

        # Seção 2: Participantes
        readme.write("## 👥 Participantes\n\n")
        readme.write("<table style='width:100%'>\n")
