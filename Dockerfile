FROM python:3.11-slim
WORKDIR /app
COPY . /app
RUN pip install --no-cache-dir -r requirements.txt || true
# Run the auto test on container start
CMD ["python", "-u", "auto_test.py"]