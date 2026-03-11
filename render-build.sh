#!/usr/bin/env bash
# exit on error
set -o errexit

echo "Updating pip and build tools..."
python -m pip install --upgrade pip setuptools wheel

echo "Installing requirements..."
pip install -r requirements.txt

echo "Build complete!"
