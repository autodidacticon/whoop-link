#!/bin/bash
# Creates the dev database used by Atlas for migration planning (migrate down).
# Mounted as a docker-entrypoint-initdb.d script for the postgres container.
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    SELECT 'CREATE DATABASE wellness_pledge_dev OWNER $POSTGRES_USER'
    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'wellness_pledge_dev')\gexec
EOSQL
