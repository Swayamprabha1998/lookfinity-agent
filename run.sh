#!/bin/bash
# Lookfinity AI Agent Startup Script

echo "=== Lookfinity SmartOps Agent Platform ==="

# Get directory where run.sh is located
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

echo "Installing requirements..."
python3 -m pip install --upgrade -r requirements.txt

echo "Starting Lookfinity API & Dashboard Server..."


echo "Open your browser at: http://localhost:8000"
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
