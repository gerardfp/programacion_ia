FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml .
RUN python -c "import tomllib; print('\n'.join(tomllib.load(open('pyproject.toml','rb'))['project']['dependencies']))" > /tmp/deps && pip install --no-cache-dir -r /tmp/deps
COPY negocio.py proveedor.py panel.html ./
CMD ["uvicorn","proveedor:app","--host","0.0.0.0","--port","8000"]
