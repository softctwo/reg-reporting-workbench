FROM python:3.11-slim

WORKDIR /workspace
COPY specs /workspace/specs
COPY server-sandbox/requirements.txt /workspace/server-sandbox/requirements.txt
RUN pip install --no-cache-dir -r /workspace/server-sandbox/requirements.txt

COPY server-sandbox/app /workspace/server-sandbox/app
WORKDIR /workspace/server-sandbox
ENV PYTHONPATH=/workspace/server-sandbox

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
