
FROM python:3.10-slim
WORKDIR /app
COPY . /data
RUN pip install pandas openpyxl
CMD ["python", "/data/src_main.py"]
