FROM debian:trixie-slim AS guard
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev linux-libc-dev libseccomp-dev
COPY parser_guard.c /tmp/parser_guard.c
RUN gcc -O2 -Wall -Wextra -Werror -o /parser-guard /tmp/parser_guard.c -lseccomp

FROM debian:trixie-slim AS java-tools
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl unzip
RUN curl -fsSL 'https://github.com/pmd/pmd/releases/download/pmd_releases%2F7.17.0/pmd-dist-7.17.0-bin.zip' -o /tmp/pmd.zip \
 && echo '440f6855769c1a651cebd735133cba188df077881af31bd923766b869482bebd  /tmp/pmd.zip' | sha256sum -c - \
 && unzip -q /tmp/pmd.zip -d /tmp
# Only the Java engine and its runtime dependencies belong in the API.
WORKDIR /tmp/pmd-bin-7.17.0/lib
RUN mkdir -p /pmd/lib && cp ../LICENSE /pmd/ && cp \
    pmd-cli-*.jar pmd-core-*.jar pmd-java-*.jar asm-*.jar commons-lang3-*.jar \
    gson-*.jar picocli-*.jar pcollections-*.jar Saxon-*.jar slf4j-*.jar \
    xmlresolver-*.jar antlr4-runtime-*.jar progressbar-*.jar checker-qual-*.jar \
    error_prone_annotations-*.jar nice-xml-messages-*.jar jul-to-slf4j-*.jar /pmd/lib/

FROM node:24-bookworm-slim AS tools
WORKDIR /tools
COPY package*.json ./
RUN npm ci --omit=dev --ignore-scripts

FROM python:3.14-slim-trixie
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PARSER_ISOLATION=true
COPY --from=guard /parser-guard /usr/local/bin/parser-guard
COPY --from=tools /usr/local/bin/node /usr/local/bin/node
COPY --from=tools /tools/node_modules ./node_modules
COPY --from=java-tools /pmd ./pmd-bin-7.17.0
COPY requirements.txt ./
RUN apt-get update && apt-get upgrade -y --no-install-recommends \
 && apt-get install -y --no-install-recommends openjdk-21-jdk-headless util-linux libatomic1 libseccomp2 \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir -r requirements.txt \
 && python -m pip check \
 && python -m pip uninstall -y setuptools pip \
 && python -I -c "import importlib.util as u; assert not any(u.find_spec(p) for p in ('pip', 'setuptools'))" \
 && useradd --uid 47213 --create-home lens && node --version && java -version && javac -version && prlimit --version
COPY app ./app
RUN javac -proc:none --release 21 -d /app/app /app/app/Inspect.java
RUN java -Xmx128m -version && python -I -m bandit --version && ruff --version && node -e "require('eslint');require('typescript')"
COPY migrations ./migrations
COPY alembic.ini analyze.cjs ./
USER lens
EXPOSE 8000
CMD ["sh","-c","alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log --no-proxy-headers"]
