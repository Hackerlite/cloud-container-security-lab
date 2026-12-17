FROM python:3.12-alpine
WORKDIR /app
COPY index.html .
EXPOSE 8080
RUN adduser -D appuser
USER appuser
CMD ["python", "-m", "http.server", "8080"]