#!/bin/bash
set -e

echo "Aguardando banco de dados..."
sleep 3

echo "Aplicando migrações..."
python manage.py migrate --noinput

echo "Coletando arquivos estáticos..."
python manage.py collectstatic --noinput

echo "Iniciando servidor Daphne..."
exec daphne -b 0.0.0.0 -p 8000 app.asgi:application
