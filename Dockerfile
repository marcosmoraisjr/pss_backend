# Imagem base
FROM python:3.11-slim

# Define o diretório de trabalho
WORKDIR /app

# Instala git (necessário para dependências do requirements.txt)
RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/*

# Copia dependências
COPY requirements.txt /app/

# Instala dependências
RUN pip install --no-cache-dir -r requirements.txt

# Copia o restante do projeto
COPY . /app/

# Porta padrão
EXPOSE 3000

# Comando default
CMD ["python", "manage.py", "runserver", "0.0.0.0:3000"]