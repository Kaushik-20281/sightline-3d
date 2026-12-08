FROM python:3.12-slim
RUN useradd --create-home --shell /bin/bash sightline
WORKDIR /app
COPY src/ ./src/
USER sightline
ENV PYTHONPATH=/app/src
EXPOSE 8010
CMD ["python", "-m", "sightline", "--port", "8010"]