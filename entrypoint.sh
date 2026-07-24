#!/bin/sh
set -e

echo "Applying database migrations..."
tries=0
until uv run alembic upgrade head; do
    tries=$((tries + 1))
    if [ "$tries" -ge 5 ]; then
        echo "Migrations failed after $tries attempts, giving up" >&2
        exit 1
    fi
    echo "Database not ready, retrying in $((tries * 2))s..."
    sleep $((tries * 2))
done

exec uv run uvicorn net_monitor.main:app --host 0.0.0.0 --port "${PORT:-8000}"
