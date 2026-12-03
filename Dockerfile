FROM python:3.11-slim-bookworm AS compiler
RUN pip install --no-cache-dir --target /toolchain ziglang==0.14.1

FROM node:22-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=compiler /toolchain/ziglang configuracion/compilador/ziglang
COPY cpu cpu
COPY core core
COPY isa isa
COPY interfaz interfaz
COPY tests tests
ENV ARQUILAB_HOST=0.0.0.0 PORT=10000
USER node
RUN python3 -B -m unittest discover -s tests -q && node --test interfaz/test/*.test.js
RUN node --input-type=module -e "import { compileC } from './interfaz/compilador.mjs'; import { readFileSync } from 'node:fs'; await compileC(readFileSync('tests/programs/suma_cuadrados.c', 'utf8'));"
EXPOSE 10000
CMD ["node", "interfaz/server.mjs"]
