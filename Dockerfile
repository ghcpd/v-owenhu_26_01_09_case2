FROM python:3.11-slim
WORKDIR /app
COPY . /app
RUN pip install --no-cache-dir -r requirements.txt || true
# run tests by default
CMD ["python", "auto_test.py"]
