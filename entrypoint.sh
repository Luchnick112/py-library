#!/bin/sh

# Чекаємо PostgreSQL
echo "Waiting for PostgreSQL..."
while ! pg_isready -h db -p 5432 -U library; do
  sleep 1
done
echo "PostgreSQL started"

# Запуск команд
exec "$@"
