FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN grep -vi 'pyside6' requirements.txt > /tmp/req_server.txt && \
    pip install --no-cache-dir -r /tmp/req_server.txt && \
    rm -f /tmp/req_server.txt
COPY . .
EXPOSE 5000
CMD ["python", "app.py"]
