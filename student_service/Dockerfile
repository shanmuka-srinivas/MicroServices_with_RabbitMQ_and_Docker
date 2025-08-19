FROM python:latest

WORKDIR /myapp4

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["sh", "-c", "python main.py && uvicorn routes:app --host 0.0.0.0 --port 8000"]