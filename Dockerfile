FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt ./requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# By default, run the test suite. You can override this
# at runtime, e.g.:
#   docker run --rm email-toolkit python -m email_validator.cli --file examples/emails.txt
CMD ["pytest"]

