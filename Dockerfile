# 1. Usar una imagen base de Python
FROM python:3.10-slim

# 2. Instalar FFMPEG (el recortador de video)
RUN apt-get update && apt-get install -y ffmpeg && rm -rf /var/lib/apt/lists/*

# 3. Preparar el directorio de trabajo
WORKDIR /app

# 4. Copiar los archivos de requisitos e instalarlos
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copiar el resto de nuestros archivos (app.py y service_account.json)
COPY . .

# 6. Exponer el puerto y correr la aplicación
ENV PORT=8080
CMD ["python", "app.py"]