#!/usr/bin/env bash
# Build script used by Render (and usable on any PaaS).
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input
