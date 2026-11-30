FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=10000
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 minic
COPY compiler.py web_app.py web_worker.py ./
COPY web/ web/
COPY examples/ examples/
USER minic
EXPOSE 10000
CMD ["python", "web_app.py", "--host", "0.0.0.0", "--no-browser"]
