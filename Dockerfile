FROM postgres:15-bookworm

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DJANGO_SECRET_KEY=docker-dev-secret-key-change-me
ENV DJANGO_DEBUG=True
ENV DB_NAME=charity_db
ENV DB_USER=charity_user
ENV DB_PASSWORD=charity_password
ENV DB_HOST=localhost
ENV DB_PORT=5432
ENV VIRTUAL_ENV=/opt/venv
ENV PATH="$VIRTUAL_ENV/bin:$PATH"
ENV PGDATA=/var/lib/postgresql/15/main
ENV PGUSER=postgres

WORKDIR /app

RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    gcc \
    libpq-dev \
    git \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv $VIRTUAL_ENV

RUN pip install --upgrade pip

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN chmod +x /app/start.sh

RUN git config --global user.email "docker@example.com" && \
    git config --global user.name "Docker" && \
    git init && \
    git add -A && \
    git commit -m "Initial commit"

EXPOSE 8000

CMD ["/app/start.sh"]
