import { execFile } from 'node:child_process';
import { access, mkdtemp, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const maxBytes = 1024 * 1024;
const bundle = fileURLToPath(new URL('../configuracion/compilador/ziglang/', import.meta.url));
const zig = join(bundle, process.platform === 'win32' ? 'zig.exe' : 'zig');

function invoke(command, args, source = '') {
  return new Promise((resolve, reject) => {
    const child = execFile(command, args, {
      windowsHide: true, timeout: 15000, maxBuffer: maxBytes, encoding: 'utf8',
    }, (error, stdout, stderr) => {
      if (!error) return resolve(stdout);
      if (error.code === 'ENOENT') return reject(new Error('No se encontró Clang. Consultá la instalación del compilador en interfaz/README.md.'));
      if (error.killed) return reject(new Error('La compilación superó el límite de tiempo.'));
      if (error.code === 'ERR_CHILD_PROCESS_STDIO_MAXBUFFER') return reject(new Error('La salida del compilador supera 1 MiB.'));
      reject(new Error(stderr.trim() || 'El compilador no pudo generar el ensamblador.'));
    });
    // Un diagnóstico temprano puede cerrar la entrada antes de recibir todo el archivo.
    child.stdin.on('error', error => { if (error.code !== 'EPIPE') reject(error); });
    child.stdin.end(source, 'utf8');
  });
}

async function toolchain() {
  if (!process.env.ARQUILAB_CLANG && await access(zig).then(() => true, () => false)) {
    return { command: zig, prefix: ['clang'], headers: join(bundle, 'lib', 'include') };
  }
  const command = process.env.ARQUILAB_CLANG || 'clang';
  const resources = await invoke(command, ['-print-resource-dir']);
  return { command, prefix: [], headers: join(resources.trim(), 'include') };
}

export async function compileC(source) {
  if (typeof source !== 'string' || !source.trim() || source.includes('\0')) {
    throw new Error('Elegí un archivo C de texto con una función main.');
  }
  if (Buffer.byteLength(source) > maxBytes) throw new Error('El archivo C supera 1 MiB.');
  const { command, prefix, headers } = await toolchain();
  const directory = await mkdtemp(join(tmpdir(), 'arquilab-c-'));
  try {
    const overlay = join(directory, 'headers.json');
    const include = join(directory, 'include');
    // El archivo cargado solo comparte con el preprocesador las cabeceras de Clang.
    await writeFile(overlay, JSON.stringify({
      version: 0, fallthrough: false,
      roots: [{ type: 'directory-remap', name: include, 'external-contents': headers }],
    }));
    const assembly = await invoke(command, [...prefix, '--target=riscv32-unknown-elf',
      '-march=rv32gc', '-mabi=ilp32d', '-std=c17', '-O0', '-ffreestanding',
      '-fno-stack-protector', '-fno-addrsig', '-fno-ident', '-fno-verbose-asm',
      '-fno-color-diagnostics', '-ferror-limit=4', '-nostdinc', '-ivfsoverlay', overlay,
      '-isystem', include, '-S', '-x', 'c', '-', '-o', '-'], source);
    if (!/^main:[ \t]*(?:#.*)?\r?$/m.test(assembly)) {
      throw new Error('El archivo C debe definir la función main para iniciar la simulación.');
    }
    return assembly;
  } finally {
    await rm(directory, { recursive: true, force: true });
  }
}
