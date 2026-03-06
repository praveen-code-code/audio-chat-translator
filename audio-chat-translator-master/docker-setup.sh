#!/bin/bash

# Audio Chat Translator - Docker Setup Script
# One-command setup for your friend

set -e

echo "🎵 Audio Chat Translator - Docker Setup"
echo "==================================="
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    echo "Visit: https://docs.docker.com/get-docker/"
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    echo "Visit: https://docs.docker.com/compose/install/"
    exit 1
fi

echo "✅ Docker and Docker Compose found!"
echo ""

# Check if we're in the right directory
if [ ! -f "docker-compose.yml" ]; then
    echo "❌ docker-compose.yml not found. Please run this script from the project directory."
    exit 1
fi

echo "🏗️  Building Docker image..."
echo ""

# Build and run with Docker Compose
docker-compose up --build

echo ""
echo "🎉 Setup complete! Application is running at http://localhost:8000"
echo "🛑 Press Ctrl+C to stop the server"
