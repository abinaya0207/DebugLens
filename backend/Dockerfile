FROM node:24-bookworm-slim AS tools
WORKDIR /tools
COPY package*.json ./
RUN npm ci --omit=dev --ignore-scripts

FROM python:3.14-slim-trixie
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY --from=tools /usr/local/bin/node /usr/local/bin/node
COPY --from=tools /tools/node_modules ./node_modules
COPY requirements.txt ./
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-21-jdk-headless curl unzip util-linux libatomic1 \
 && curl -fsSL 'https://github.com/pmd/pmd/releases/download/pmd_releases%2F7.17.0/pmd-dist-7.17.0-bin.zip' -o /tmp/pmd.zip \
 && echo '440f6855769c1a651cebd735133cba188df077881af31bd923766b869482bebd  /tmp/pmd.zip' | sha256sum -c - \
 && unzip -q /tmp/pmd.zip && rm /tmp/pmd.zip \
 && pip install --no-cache-dir -r requirements.txt \
 && useradd --create-home lens && node --version && java -version && javac -version && prlimit --version
COPY app ./app
RUN java -Xmx128m -version && python -I -m bandit --version && ruff --version && node -e "require('eslint');require('typescript')"
COPY migrations ./migrations
COPY alembic.ini analyze.cjs ./
USER lens
EXPOSE 8000
CMD ["sh","-c","alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log --no-proxy-headers"]
