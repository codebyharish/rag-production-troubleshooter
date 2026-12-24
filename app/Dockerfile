FROM python:3.12-slim

# kubectl reads live context from the cluster.
COPY --from=registry.k8s.io/kubectl:v1.36.1 /bin/kubectl /usr/local/bin/kubectl

WORKDIR /srv
ENV PYTHONUNBUFFERED=1

COPY app/requirements.txt app/requirements.txt
RUN pip install --no-cache-dir -r app/requirements.txt

COPY app app

RUN useradd --uid 10001 assistant && mkdir -p .cache && chown assistant .cache
USER 10001
EXPOSE 8001
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
