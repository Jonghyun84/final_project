FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
# --host 0.0.0.0 가 없으면 컨테이너 밖에서 접속 불가
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
