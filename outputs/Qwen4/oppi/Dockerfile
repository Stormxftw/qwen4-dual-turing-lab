FROM node:24.22.3-bookworm-slim
WORKDIR /opt/oppi/lock
COPY lock/package*.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund --fetch-retries=1 && npm cache clean --force
WORKDIR /opt/oppi
COPY extension/oppi.ts extension/
COPY bin/oppi bin/
RUN sed -i 's/\r$//' bin/oppi && chmod +x bin/oppi && ./bin/oppi --version
ENV HOME=/tmp PI_CODING_AGENT_DIR=/tmp/pi PI_SKIP_VERSION_CHECK=1 OPPI_BASH_TIMEOUT=45 OPPI_MAX_OUTPUT_CHARS=3500
USER node
WORKDIR /tmp
ENTRYPOINT ["/opt/oppi/bin/oppi"]
