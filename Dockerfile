FROM python:3.12-slim

# Loan and due dates come from date.today(). Without this the container runs
# on UTC and disagrees with the host's date every evening after 7 PM Eastern.
ENV TZ=America/Toronto \
    FLASK_DEBUG=0 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY library-management/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY library-management/ .

EXPOSE 5000

CMD ["python", "run.py"]
