# Dockerfile
FROM python:3.10-slim

# Dependências do sistema (para pandas/openpyxl)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    default-libmysqlclient-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Diretório da aplicação
WORKDIR /app

# Copia requirements e instala (cache de layers)
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copia o código
COPY . /app

# Expor porta do Flask/Gunicorn
ENV PORT 5000
EXPOSE 5000

# Comando para produção: gunicorn com 4 workers
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "main:app", "--workers", "4", "--threads", "2"]
