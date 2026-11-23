FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

WORKDIR /srv
COPY lab ./lab

RUN useradd --system --no-create-home lab
USER lab

CMD ["python", "-m", "lab"]
