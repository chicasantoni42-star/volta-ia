# Volta IA en la nube (Hugging Face Spaces, Render, Koyeb o cualquier servicio con Docker)
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PORT=7860 ZONA_HORARIA=America/Tegucigalpa
RUN useradd -m -u 1000 volta
WORKDIR /home/volta/app

COPY --chown=volta requirements.txt .
RUN pip install -r requirements.txt

COPY --chown=volta . .
RUN mkdir -p manuales/variadores manuales/motores imagenes && chown -R volta /home/volta/app
USER volta

EXPOSE 7860
CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
