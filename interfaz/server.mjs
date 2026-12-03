import { createServer } from 'node:http';
import { serveMotor } from './motor.mjs';
import { readFile, realpath, stat } from 'node:fs/promises';
import { extname, isAbsolute, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const publicDirectory = await realpath(fileURLToPath(new URL('./public/', import.meta.url)));
const host = process.env.ARQUILAB_HOST || '127.0.0.1';
const port = Number(process.env.PORT ?? 4173);
const contentTypes = {
  '.css': 'text/css; charset=utf-8',
  '.html': 'text/html; charset=utf-8',
  '.ico': 'image/x-icon',
  '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.woff2': 'font/woff2',
};

if (!Number.isInteger(port) || port < 0 || port > 65535) {
  console.error('PORT debe ser un número entero entre 0 y 65535.');
  process.exit(1);
}

async function findAsset(pathname) {
  const segments = pathname === '/' ? ['index.html'] : pathname.slice(1).split('/');
  if (segments.some(segment => !segment || segment.startsWith('.') || /[\\:\0]/.test(segment))) {
    return null;
  }
  const filename = await realpath(resolve(publicDirectory, ...segments));
  const localPath = relative(publicDirectory, filename);
  if (!localPath || localPath === '..' || localPath.startsWith('..' + sep) || isAbsolute(localPath)) {
    return null;
  }
  return (await stat(filename)).isFile() ? filename : null;
}

const server = createServer(async (request, response) => {
  response.setHeader('X-Content-Type-Options', 'nosniff');
  response.setHeader('Cache-Control', 'no-store');
  if (request.url === '/api/uniciclo') {
    try { await serveMotor(request, response); } catch { response.destroy(); }
    return;
  }
  if (request.url === '/pipeline_raw.s' && request.method === 'GET') {
    try {
      const source = await readFile(new URL('../tests/programs/pipeline_raw.s', import.meta.url));
      response.writeHead(200, {'Content-Type':'text/plain; charset=utf-8'}).end(source);
    } catch { response.writeHead(404).end(); }
    return;
  }
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    response.writeHead(405, { Allow: 'GET, HEAD' }).end();
    return;
  }

  try {
    const pathname = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
    const filename = await findAsset(pathname);
    if (!filename) {
      response.writeHead(404).end();
      return;
    }
    const body = request.method === 'HEAD' ? undefined : await readFile(filename);
    const contentType = contentTypes[extname(filename).toLowerCase()] ?? 'application/octet-stream';
    response.writeHead(200, { 'Content-Type': contentType }).end(body);
  } catch (error) {
    if (error instanceof URIError || error.code === 'ERR_INVALID_URL') {
      response.writeHead(400).end();
    } else if (['ENOENT', 'ENOTDIR', 'EACCES', 'EPERM'].includes(error.code)) {
      response.writeHead(404).end();
    } else {
      console.error(error.message);
      response.writeHead(500).end();
    }
  }
});

server.on('error', error => {
  console.error(error.code === 'EADDRINUSE' ? `El puerto ${port} ya está en uso. Podés cambiar PORT.` : error.message);
  process.exitCode = 1;
});
server.listen(port, host, () => {
  console.log(`Simulador disponible en http://${host}:${server.address().port}`);
});
