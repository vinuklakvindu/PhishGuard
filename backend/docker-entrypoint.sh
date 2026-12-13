#!/bin/sh
set -e
echo "Applying database migrations"
flask db upgrade
if [ ! -f "$MODEL_DIR/model.joblib" ]; then
  echo "No model found: training on the sample data"
  python -m app.ml.train --out "$MODEL_DIR"
fi
flask seed
# One process so the in-memory rate limiter sees every request.
exec gunicorn --bind 0.0.0.0:5000 --workers 1 --threads 8 --timeout 120 "app:create_app()"
