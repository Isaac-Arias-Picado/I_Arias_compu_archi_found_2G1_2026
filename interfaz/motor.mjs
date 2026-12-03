import { spawn } from 'node:child_process';
import { compileC } from './compilador.mjs';
import { readFile } from 'node:fs/promises';
import { createInterface } from 'node:readline';
import { fileURLToPath } from 'node:url';

const script = fileURLToPath(new URL('./motor.py', import.meta.url));
const configured = await readFile(new URL('../configuracion/python.txt', import.meta.url), 'utf8').catch(() => '');
const python = process.env.ARQUILAB_PYTHON || configured.trim() || (process.platform === 'win32' ? 'python' : 'python3');
let worker;

function requestFrame(message) {
  if (!worker) {
    const child = spawn(python, ['-B', '-X', 'utf8', '-u', script], {windowsHide:true, stdio:['pipe','pipe','inherit']});
    const queue = [];
    worker = {child, queue};
    const fail = () => {
      if (worker?.child === child) worker = null;
      for (const waiting of queue.splice(0)) waiting.reject(new Error('Motor Python no disponible. Verificá ARQUILAB_PYTHON y volvé a ensamblar.'));
    };
    child.once('error', fail);
    child.once('close', fail);
    child.stdin.on('error', fail);
    createInterface({input:child.stdout}).on('line', line => {
      const pending = queue.shift();
      if (!pending) return;
      try { pending.resolve(JSON.parse(line)); } catch (error) { pending.reject(error); }
    });
  }
  return new Promise((resolve,reject) => {
    worker.queue.push({resolve,reject});
    worker.child.stdin.write(JSON.stringify(message) + '\n');
  });
}

export async function serveMotor(req, res) {
  res.setHeader('Content-Type','application/json; charset=utf-8');
  function reply(status, data) { res.writeHead(status).end(JSON.stringify(data)); }
  if (req.method !== 'POST') return reply(405,{error:'Se requiere POST.'});
  if (!req.headers['content-type']?.startsWith('application/json') ||
      (req.headers.origin && !['http://', 'https://'].some(scheme => req.headers.origin === scheme + req.headers.host))) return reply(403,{error:'Solicitud no permitida.'});
  let size = 0;
  const chunks = [];
  for await (const part of req) {
    size += part.length;
    if (size > 2 * 1024 * 1024) return reply(413,{error:'Archivo demasiado grande.'});
    chunks.push(part);
  }
  let data;
  try { data = JSON.parse(Buffer.concat(chunks).toString()); } catch { return reply(400,{error:'JSON inválido.'}); }
  if (data?.action === 'compile') {
    try {
      return reply(200, {assembly: await compileC(data.source)});
    } catch (error) {
      return reply(422, {error: error.message});
    }
  }
  if (!['assemble','step','run','reset','run_pair'].includes(data?.action) ||
      (data.action === 'assemble' && typeof data.source !== 'string')) return reply(400,{error:'Operación inválida.'});
  try {
    const result = await requestFrame(data);
    reply(result.error !== undefined ? 422 : 200,result);
  } catch (error) { reply(503,{error:error.message}); }
}
