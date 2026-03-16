FROM python:3.13-alpine3.23
LABEL maintainer="kharkivnick@gmail.com"

ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apk add --no-cache gcc musl-dev postgresql-dev postgresql-client

COPY requirements.txt requirements.txt

RUN pip install --no-cache-dir --upgrade pip && pip install -r requirements.txt

RUN adduser --disabled-password --no-create-home django-user

COPY . .

RUN chown -R django-user:django-user /app

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

USER django-user

ENTRYPOINT ["/entrypoint.sh"]
