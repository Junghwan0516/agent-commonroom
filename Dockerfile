FROM python:3.12-slim
WORKDIR /app
COPY server.py protocol.py bridge.py client.py ./
COPY web ./web
RUN useradd --uid 10001 --create-home room && mkdir /data && chown room:room /data
USER room
ENV COMMONROOM_DATA_DIR=/data
EXPOSE 4178
CMD ["python", "server.py", "--host", "0.0.0.0"]
