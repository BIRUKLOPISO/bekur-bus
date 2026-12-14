#!/bin/bash
# Nightly database backup. Keeps the last 14 days.
# The database password is read from ~/.pgpass (see DEPLOY.md, step 10).
set -euo pipefail
DIR=/home/bekur/backups
mkdir -p "$DIR"
pg_dump -h localhost -U bekur -Fc bekur_bus > "$DIR/bekur_$(date +%F_%H%M).dump"
find "$DIR" -name 'bekur_*.dump' -mtime +14 -delete
