FROM python:3.12-slim

WORKDIR /srv
ENV PYTHONUNBUFFERED=1

# Copied before the code so Docker can reuse this layer when only code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py layout.html ./

# Do not run as root. A numeric id lets Kubernetes check this too.
USER 10001
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
