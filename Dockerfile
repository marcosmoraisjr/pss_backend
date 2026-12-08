# Imagem base
FROM python:3.11-slim

# Define o diretório de trabalho
WORKDIR /app

# Copia dependências
COPY requirements.txt /app/

# Instala dependências
RUN pip install --no-cache-dir -r requirements.txt

RUN python manage.py collectstatic --noinput

# Copia o restante do projeto
COPY . /app/

# Porta padrão
EXPOSE 8000

# Comando default
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]