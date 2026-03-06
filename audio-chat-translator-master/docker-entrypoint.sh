#!/bin/bash

# Exit on error
set -e

echo "Starting Audio Chat Translator Docker Setup..."

# Wait for database (if using external DB)
# echo "Waiting for database..."
# while ! nc -z db 5432; do
#   sleep 0.1
# done
# echo "Database is ready!"

# Run Django migrations
echo "Running Django migrations..."
python manage.py makemigrations --noinput
echo "Migrations created successfully."

python manage.py migrate --noinput
echo "Migrations applied successfully."

# Collect static files
echo "Collecting static files..."
python manage.py collectstatic --noinput
echo "Static files collected successfully."

# Create superuser if needed (optional)
# echo "Creating superuser..."
# python manage.py createsuperuser --noinput --username admin --email admin@example.com || true

echo "Starting Django development server..."
echo "Application will be available at http://localhost:8000"
echo "Press Ctrl+C to stop the server."

# Start the server
exec python manage.py runserver 0.0.0.0:8000
