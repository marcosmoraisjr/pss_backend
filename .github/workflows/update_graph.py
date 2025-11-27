# .github/workflows/update_graph.py (Versão: Contagem de Commits)

import os
import sys
import subprocess
import matplotlib.pyplot as plt

# --- Configuração ---
if len(sys.argv) < 2:
    print("Erro: O caminho base do repositório não foi fornecido.")
    sys.exit(1)
    
BASE_DIR = sys.argv[1]
IMAGENS_DIR = os.path.join(BASE_DIR, "imagens")
os.makedirs(IMAGENS_DIR, exist_ok=True)

NOME_ARQ_GRAFICO_COMMITS = "grafico_commits_autores.png"
CAMINHO_GRAFICO_COMMITS = os.path.join(IMAGENS_DIR, NOME_ARQ_GRAFICO_COMMITS)

# --- Funções de Processamento e Geração ---

def coletar_dados_commits(path_dir: str) -> dict[str, int]:
    """
    Executa 'git shortlog' e processa a saída para um dicionário {autor: commits}.
    """
    print("Executando 'git shortlog' para coletar commits...")
    try:
        # Comando Git para obter a contagem de commits por autor (sem merge commits)
        # O cwd (current working directory) é o BASE_DIR (raiz do repo)
        resultado = subprocess.run(
            ['git', 'shortlog', '-s', '-n', '--all', '--no-merges'], 
            cwd=path_dir,
            capture_output=True,
            text=True,
            check=True # Levanta erro se o comando falhar
        )
    except subprocess.CalledProcessError as e:
        print(f"Erro ao executar git shortlog: {e.stderr}")
        return {}
    except FileNotFoundError:
        print("Erro: O comando 'git' não foi encontrado. Certifique-se de que o Git está instalado.")
        return {}

    dados_commits = {}
    
    # Processa cada linha da saída
    for line in resultado.stdout.strip().split('\n'):
        if line.strip():
            try:
                # O formato é:   <contagem>\t<autor>
                parts = line.strip().split('\t')
                if len(parts) == 2:
                    count = int(parts[0].strip())
                    author = parts[1].strip()
                    
                    # Ignorar o bot do GitHub nos commits (opcional, mas comum em gráficos de contribuição)
                    if '[bot]' not in author.lower():
                         dados_commits[author] = count
                    else:
                         # Manter o bot, mas mudar o nome para algo mais limpo no gráfico
                         dados_commits["GitHub Actions [Bot]"] = count
                         
            except ValueError:
                continue
    
    # Ordena os dados (o git shortlog já faz isso, mas garantimos)
    dados_ordenados = dict(sorted(dados_commits.items(), key=lambda item: item[1], reverse=True))
    
    return dados_ordenados

def gerar_grafico_barras_commits(dados_commits: dict[str, int], caminho_saida: str) -> bool:
    """
    Gera um gráfico de barras horizontal com a contagem de commits.
    """
    if not dados_commits:
        print(f"Resultado: Falha. Dados de commits vazios.")
        return False
        
    # Extrai autores (rótulos Y) e contagens (valores X)
    autores = list(dados_commits.keys())
    contagens = list(dados_commits.values())
    
    # Inverte a ordem para que o maior valor fique no topo do gráfico horizontal
    autores.reverse()
    contagens.reverse()

    try:
        # Configurações do Matplotlib
        plt.style.use('seaborn-v0_8-darkgrid') 
        # Ajusta o tamanho da figura baseado no número de autores para evitar compressão
        altura_figura = max(6, len(autores) * 0.8) 
        fig, ax = plt.subplots(figsize=(10, altura_figura))
        
        # Cria o gráfico de barras horizontal
        barras = ax.barh(autores, contagens, color='#3776AB') # Cor Python/Porto Seguro
        
        ax.set_title('Contagem de Commits por Autor (Sem Merges)', fontsize=16, pad=20)
        ax.set_xlabel('Número de Commits', fontsize=12)
        ax.set_ylabel('Autor', fontsize=12)
        
        # Adiciona os rótulos de dados (o número de commits) ao lado de cada barra
        for bar in barras:
            ax.text(
                bar.get_width() + 1,  # Posição X (um pouco à frente da barra)
                bar.get_y() + bar.get_height()/2, # Posição Y (no meio da barra)
                f'{int(bar.get_width()):,}',      # O valor do commit formatado
                va='center',                      # Alinhamento vertical
                fontsize=10                       # Tamanho da fonte
            ).set_color('black')
            
        # Garante que o rótulo da barra não seja cortado
        ax.set_xlim(right=max(contagens) * 1.15) 
        
        plt.tight_layout()
        plt.savefig(caminho_saida, format='png', dpi=100)
        plt.close(fig)
        
        print(f"Resultado: Sucesso. Gráfico de barras salvo como {NOME_ARQ_GRAFICO_COMMITS}")
        return True
    
    except Exception as e:
        print(f"Resultado: Erro. Falha ao gerar o gráfico de barras com Matplotlib: {e}")
        return False

# -------------------- Main --------------------
if __name__ == "__main__":
    commits_data = coletar_dados_commits(BASE_DIR)
    gerar_grafico_barras_commits(commits_data, CAMINHO_GRAFICO_COMMITS)
