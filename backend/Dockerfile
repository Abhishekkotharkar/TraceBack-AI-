FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv/traceback
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY backend/tests ./tests
COPY backend/pytest.ini ./pytest.ini
COPY backend/alembic.ini ./alembic.ini
COPY database/alembic ./alembic
RUN addgroup --system --gid 10001 traceback \
    && adduser --system --uid 10001 --ingroup traceback --home /srv/traceback traceback
USER 10001:10001
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
