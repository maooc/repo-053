#!/bin/bash
set -e

POSTGRES_USER=charity_user
POSTGRES_PASSWORD=charity_password
POSTGRES_DB=charity_db
PGDATA=/var/lib/postgresql/15/main

echo "Initializing PostgreSQL cluster..."
if [ ! -d "$PGDATA/base" ]; then
    mkdir -p $PGDATA
    chown postgres:postgres $PGDATA
    chmod 700 $PGDATA
    su - postgres -c "/usr/lib/postgresql/15/bin/initdb -D $PGDATA"
fi

echo "Configuring PostgreSQL..."
echo "listen_addresses = 'localhost'" >> $PGDATA/postgresql.conf
echo "port = 5432" >> $PGDATA/postgresql.conf
echo "host all all 127.0.0.1/32 trust" >> $PGDATA/pg_hba.conf
echo "host all all ::1/128 trust" >> $PGDATA/pg_hba.conf
echo "local all all trust" >> $PGDATA/pg_hba.conf

chown postgres:postgres $PGDATA/postgresql.conf $PGDATA/pg_hba.conf

echo "Starting PostgreSQL..."
su - postgres -c "/usr/lib/postgresql/15/bin/pg_ctl -D $PGDATA -l $PGDATA/logfile start"

echo "Waiting for PostgreSQL to be ready..."
for i in {1..30}; do
    if su - postgres -c "/usr/lib/postgresql/15/bin/psql -c 'SELECT 1'" > /dev/null 2>&1; then
        break
    fi
    echo "PostgreSQL not ready yet, waiting..."
    sleep 1
done

echo "Setting up database and user..."
su - postgres -c "/usr/lib/postgresql/15/bin/psql -c \"CREATE USER $POSTGRES_USER WITH PASSWORD '$POSTGRES_PASSWORD';\"" || true
su - postgres -c "/usr/lib/postgresql/15/bin/psql -c \"CREATE DATABASE $POSTGRES_DB OWNER $POSTGRES_USER;\"" || true
su - postgres -c "/usr/lib/postgresql/15/bin/psql -c \"ALTER USER $POSTGRES_USER CREATEDB;\"" || true

echo "Running database migrations..."
cd /app
python manage.py migrate

echo "Seeding initial data..."
python manage.py seed_data

echo "Starting Django server..."
exec python manage.py runserver 0.0.0.0:8000
