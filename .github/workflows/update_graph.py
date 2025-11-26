# .github/workflows/update_graph.py

import os
import sys
import matplotlib.pyplot as plt
from PIL import Image

# Configuração do Caminho Base (raiz do repositório)
# Usa sys.argv[1] para receber o BASE_DIR passado pelo script principal
if len(sys.argv) < 2:
    print("Erro: O caminho base do repositório não foi fornecido.")
    sys.exit(1)
    
BASE_DIR = sys.argv[1] # Recebe o caminho base como argumento de linha de comando
IMAGENS_DIR = os.path.join(BASE_DIR, "imagens")
os.makedirs(IMAGENS_DIR, exist_ok=True)

# -------------------- Configuração da Contagem --------------------
# Extensões que serão contadas
EXTENSOES_CODIGO = {
    ".py", ".js", ".ts", ".html", ".css", ".java", ".php", ".c", ".cpp", 
    ".cs", ".go", ".rb", ".swift", ".kt", ".sh", ".sql", ".md" 
}

# Diretórios a ignorar na contagem (diretórios ocultos ou de dados)
DIR_IGNORADOS_CONTAGEM = {
    ".git", ".github", ".gitignore", ".env", ".env.local", "Facebook", 
    "Instagram", "Linkedin", "Twitter", "cache", "documentos", "imagens"
}

NOME_ARQ_GRAFICO_LOC = "grafico_loc_extensoes.png"
CAMINHO_GRAFICO_LOC = os.path.join(IMAGENS_DIR, NOME_ARQ_GRAFICO_LOC)

# -------------------- Funções de Contagem e Geração --------------------
def contar_linhas_por_extensao(path_dir: str) -> dict[str, int]:
    """
    Varre o diretório e conta as Linhas de Código (LOC) por extensão de arquivo.
    """
    loc_por_ext = {}
    
    for dirpath, dirnames, filenames in os.walk(path_dir):
        
        # Filtra dirnames in-place para pular diretórios ignorados
        dirnames[:] = [
            d for d in dirnames 
            if d not in DIR_IGNORADOS_CONTAGEM and not d.startswith(".")
        ]

        for filename in filenames:
            
            if filename.startswith("."):
                continue
                
            caminho_completo = os.path.join(dirpath, filename)
            
            # Garante que não está em um subdiretório ignorado
            if any(oculto in dirpath for oculto in DIR_IGNORADOS_CONTAGEM):
                 continue

            name, ext = os.path.splitext(filename)
            ext = ext.lower()

            if ext in EXTENSOES_CODIGO and os.path.isfile(caminho_completo):
                try:
                    # Contagem de linhas
                    with open(caminho_completo, 'r', encoding='utf-8', errors='ignore') as f:
                        loc = sum(1 for line in f)
                        loc_por_ext[ext] = loc_por_ext.get(ext, 0) + loc
                except OSError:
                    pass
    
    return loc_por_ext

def gerar_grafico_pizza_loc(loc_por_ext: dict[str, int], caminho_saida: str) -> bool:
    """
    Gera um gráfico de pizza com as LOC e salva como imagem PNG.
    Retorna True se o gráfico foi gerado com sucesso, False caso contrário.
    """
    if not loc_por_ext:
        print(f"Resultado: Falha. Dados de LOC vazios.")
        return False

    total_loc = sum(loc_por_ext.values())
    limite_percentual = 2 # Exibe se for maior que 2% do total
    
    dados_filtrados = {}
    outros_loc = 0
    
    for ext, loc in loc_por_ext.items():
        if (loc / total_loc) * 100 >= limite_percentual:
            dados_filtrados[ext] = loc
        else:
            outros_loc += loc
            
    if outros_loc > 0:
        dados_filtrados["Outros"] = outros_loc

    extensoes = list(dados_filtrados.keys())
    locs = list(dados_filtrados.values())
    
    def formata_autopct(pct):
        return f'{pct:.1f}%' if pct > 0 else ''

    try:
        # Configurações do Matplotlib
        plt.style.use('seaborn-v0_8-darkgrid') # Estilo mais moderno
        fig, ax = plt.subplots(figsize=(10, 8))
        
        wedges, texts, autotexts = ax.pie(
            locs, 
            labels=extensoes, 
            autopct=formata_autopct, 
            startangle=90,
            textprops={'fontsize': 10, 'color': 'black'},
            wedgeprops={'edgecolor': 'white', 'linewidth': 1}
        )
        
        ax.axis('equal')
        ax.set_title(f'Linhas de Código por Extensão ({total_loc:,} LOC Total)'.replace(',', '.'), fontsize=16, pad=20)
        
        # Otimiza a legenda (move para fora do gráfico)
        ax.legend(wedges, [f'{e}: {l:,}'.replace(',', '.') for e, l in dados_filtrados.items()],
                  title="Extensões (LOC)",
                  loc="center left",
                  bbox_to_anchor=(1.05, 0.5))

        plt.tight_layout(rect=[0, 0, 1, 1]) # Ajusta para caber
        plt.savefig(caminho_saida, format='png', dpi=100)
        plt.close(fig)
        
        # Retorna o nome do arquivo (sucesso)
        print(f"Resultado: Sucesso. Gráfico salvo como {NOME_ARQ_GRAFICO_LOC}")
        return True
    
    except Exception as e:
        print(f"Resultado: Erro. Falha ao gerar o gráfico com Matplotlib: {e}")
        return False

# -------------------- Main --------------------
if __name__ == "__main__":
    loc_data = contar_linhas_por_extensao(BASE_DIR)
    gerar_grafico_pizza_loc(loc_data, CAMINHO_GRAFICO_LOC)

# O script apenas imprime o resultado e salva a imagem.
# O script principal (update-readme.py) verifica se a imagem existe.
