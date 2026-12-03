import { PROGRAMS, LIVE_MODELS, verifyProcessor } from './programs.js';
import { openPair, pausePair, loadPairProgram } from './pair.js';
import { renderHistory, renderLive } from './views.js';

const byId = id => document.getElementById(id);
const themeToggle = byId('theme-toggle');
function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  themeToggle.setAttribute('aria-pressed', String(theme === 'dark'));
  document.querySelector('meta[name="theme-color"]').content = theme === 'dark' ? '#0b162a' : '#f2f5f3';
}
setTheme(document.documentElement.dataset.theme);
themeToggle.onclick = () => {
  const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  setTheme(theme);
  try { localStorage.setItem('arquilab:tema', theme); } catch {}
};

const bench = byId('bench-body');
const dialog = byId('program-dialog');
const historyKey = 'arquilab:ejecuciones:v1';
const icons = {
  chip: '<rect x="5" y="5" width="14" height="14" rx="3"/><rect x="9" y="9" width="6" height="6" rx="1"/><path d="M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3"/>',
  history: '<path d="M3 11a9 9 0 1 1 2.5 7.2M3 5v6h6m3-5v6l4 2"/>',
  code: '<path d="m7 7-5 5 5 5m10-10 5 5-5 5m-4-14-3 18"/>',
  file: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v5h4M9 12h6m-6 4h6"/>',
  chevron: '<path d="m6 9 6 6 6-6"/>',
  reset: '<path d="M3 11a9 9 0 1 1 2.6 7M3 5v6h6"/>',
  step: '<path d="m4 5 10 7-10 7zM19 5v14"/>',
  play: '<path d="m6 4 13 8-13 8z" fill="currentColor" stroke-width="1"/>',
  pause: '<path d="M8 5v14m8-14v14" stroke-width="4"/>',
  finish: '<path d="m2 6 8 6-8 6zm9 0 8 6-8 6zm11 0v12"/>',
  compare: '<rect x="2.5" y="4" width="19" height="16" rx="2"/><path d="M12 4v16"/>',
  inspect: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9h2m3 0h5M7 15h2m3 0h5"/>',
  metrics: '<path d="M3 3v17h18M7 16v-4m5 4V6m5 10V9"/>',
  close: '<path d="m6 6 12 12M6 18 18 6"/>',
  upload: '<path d="M12 16V3m-5 5 5-5 5 5M4 16v4h16v-4"/>',
};

function icon(name) {
  return '<svg class="ico" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">' + icons[name] + '</svg>';
}
for (const holder of document.querySelectorAll('[data-icon]')) {
  holder.outerHTML = icon(holder.dataset.icon);
}

let program = PROGRAMS[0];
let timer = null;
let state = 'ready';
let view = 'compare';
let inspectorTab = 'regs';
const pairKey = 'arquilab:comparaciones:v1';
let history = readHistory(historyKey, 1);
let pairs = readHistory(pairKey, 2);
let historyPersisted = true;
let frame = null;
let session = null;
let busy = false;
let engineError = '';
let memoryPage = 0;

async function motor(action) {
  if (busy) return;
  busy = true;
  engineError = '';
  updateControls();
  try {
    const response = await fetch('/api/uniciclo', {method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({action, session, model:byId('model').value, stop_on:byId('risk-filter').value,
        source:action === 'assemble' ? program.source : undefined})});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'No se pudo ejecutar el programa.');
    verifyProcessor(byId('model').value, result.frame);
    session = result.session;
    frame = result.frame;
    frame.memory = Uint8Array.from(atob(frame.memory), char => char.charCodeAt(0));
    if (frame.halted) {
      stopTimer();
      if (!frame.fault) saveRun([frame]);
    }
    state = frame.halted ? 'done' : timer !== null ? 'running' : 'paused';
    const filter = byId('risk-filter').value;
    if (!frame.halted && frame.hazards.some(event => filter === 'any' || filter === event.kind || filter === event.resolution)) {
      stopTimer();
      state = 'hazard';
    }
    if (action === 'assemble' || action === 'reset') { state = 'ready'; showView('compare'); }
  } catch (error) {
    stopTimer();
    frame = null;
    state = 'local';
    engineError = error.message;
    showView('inspect');
  } finally {
    busy = false;
    render();
  }
}

function readHistory(key, sides) {
  try {
    const entries = JSON.parse(localStorage.getItem(key) || '[]');
    if (!Array.isArray(entries)) return [];
    return entries.filter(entry => entry && typeof entry.title === 'string'
      && Array.isArray(entry.modelIds) && entry.modelIds.length === sides
      && Array.isArray(entry.frames) && entry.frames.length === sides
      && entry.frames.every(f => f && [f.cycle, f.time_ns, f.instructions].every(Number.isFinite))).slice(0, 10);
  } catch {
    return [];
  }
}

function stopTimer() {
  if (timer !== null) window.clearInterval(timer);
  timer = null;
}

function pause() {
  if (timer === null) return;
  stopTimer();
  state = 'paused';
  updateControls();
}

function saveRun(frames) {
  const entry = {
    at: new Date().toISOString(),
    title: program.title,
    modelIds: [byId('model').value],
    frames: frames.map(({cycle, time_ns, instructions}) => ({cycle, time_ns, instructions})),
  };
  history = [entry, ...history].slice(0, 10);
  try {
    localStorage.setItem(historyKey, JSON.stringify(history));
    historyPersisted = true;
  } catch {
    historyPersisted = false;
  }
}

function drawHistory() {
  byId('history-body').innerHTML = '<h2>Comparaciones A/B</h2>' + renderHistory({models:LIVE_MODELS, entries:pairs})
    + '<h2>Ejecuciones individuales</h2>' + renderHistory({models:LIVE_MODELS, entries:history});
}

function savePair(programs, ids, results) {
  const title = programs[0] === programs[1] ? programs[0].title : programs.map((p,i) => 'AB'[i] + ' · ' + p.title).join(' / ');
  pairs = [{at:new Date().toISOString(), title, modelIds:[...ids],
    frames:results.map(({cycle, time_ns, instructions}) => ({cycle,time_ns,instructions}))}, ...pairs].slice(0,10);
  if (!byId('history-page').hidden) drawHistory();
  try { localStorage.setItem(pairKey, JSON.stringify(pairs)); return true; } catch { return false; }
}

function startPlayback() {
  stopTimer();
  timer = window.setInterval(() => {
    void motor('step');
  }, Number(byId('speed').value));
  state = 'running';
  updateControls();
}

function updateControls() {
  const unavailable = busy || !frame || state === 'done';
  for (const id of ['step', 'play', 'finish']) byId(id).disabled = Boolean(unavailable);
  byId('speed').disabled = !frame;
  byId('reset').disabled = busy || !frame;
  byId('assemble').hidden = false;
  byId('asm-editor').readOnly = busy;
  byId('assemble').disabled = busy || !program.source.trim();
  byId('choose-program').disabled = busy;
  byId('model').disabled = busy;
  byId('risk-field').hidden = !['stall','forward'].includes(byId('model').value);
  byId('risk-filter').disabled = busy;
  const playing = timer !== null;
  byId('play').innerHTML = icon(playing ? 'pause' : 'play') + '<span>' + (playing ? 'Pausar' : 'Reproducir') + '</span>';
  const names = {ready:'Listo para iniciar', paused:'En pausa', running:'En reproducción', hazard:'Pausa por riesgo', done:'Comparación finalizada', local:'Vista previa del archivo'};
  const label = engineError || frame?.fault || (busy ? 'Procesando…' : frame?.halted ? 'Finalizado · salida ' + frame.exit_code + (historyPersisted ? '' : ' · historial en esta sesión') : frame ? names[state] : 'Listo para ensamblar');
  const status = byId('run-status');
  status.dataset.state = state;
  if (status.textContent !== label) status.textContent = label;
}

function showLocalSource() {
  const box = document.createElement('section');
  box.className = 'local-panel';
  const title = document.createElement('h3');
  const note = document.createElement('p');
  const source = document.createElement('pre');
  title.textContent = program.file;
  note.textContent = 'Pulsá Ensamblar para cargar este programa en el simulador de Python.';
  source.textContent = program.source;
  box.append(title, note, source);
  bench.replaceChildren(box);
}

function renderBench() {
  if (frame) bench.innerHTML = renderLive({frame, program, view, tab:inspectorTab, page:memoryPage, model:byId('model').value});
  else showLocalSource();
}

function render() {
  updateControls();
  renderBench();
}

function showView(next) {
  view = next;
  for (const tab of document.querySelectorAll('[data-view]')) {
    const selected = tab.dataset.view === view;
    tab.setAttribute('aria-selected', String(selected));
    tab.tabIndex = selected ? 0 : -1;
    tab.disabled = Boolean(!frame && !selected);
  }
  bench.setAttribute('aria-labelledby', 'tab-' + view);
  renderBench();
}

function showPreview() {
  byId('program-name').textContent = program.title;
  byId('preview-file').textContent = program.file;
  byId('asm-editor').value = program.source;
}

byId('asm-editor').addEventListener('focus', pause);
byId('asm-editor').addEventListener('input', event => {
  stopTimer();
  if (!program.edited) {
    program = {...program, edited:true, title:program.title + ' (editado)'};
    byId('program-name').textContent = program.title;
  } else {
    program = {...program};
  }
  program.source = event.target.value;
  frame = null;
  engineError = '';
  state = 'local';
  showView('inspect');
  updateControls();
});

function selectProgram(next) {
  frame = null;
  engineError = '';
  memoryPage = 0;
  program = next;
  inspectorTab = 'regs';
  stopTimer();
  view = 'inspect';
  showPreview();
  showView(view);
  void motor('assemble');
}

function changePage(page) {
  pause();
  byId('sim-page').hidden = page !== 'sim';
  byId('history-page').hidden = page !== 'history';
  byId('pair-page').hidden = page !== 'pair';
  if (page === 'pair') openPair(program, savePair);
  else pausePair();
  document.querySelector('.demo-label').hidden = page === 'pair';
  for (const button of document.querySelectorAll('[data-page]')) {
    if (button.dataset.page === page) button.setAttribute('aria-current', 'page');
    else button.removeAttribute('aria-current');
  }
  if (page === 'history') drawHistory();
}

for (const button of document.querySelectorAll('[data-page]')) {
  button.addEventListener('click', () => changePage(button.dataset.page));
}
for (const tab of document.querySelectorAll('[data-view]')) {
  tab.addEventListener('click', () => showView(tab.dataset.view));
  tab.addEventListener('keydown', event => {
    const tabs = [...document.querySelectorAll('[data-view]:enabled')];
    const index = tabs.indexOf(tab);
    const next = {ArrowLeft:(index - 1 + tabs.length) % tabs.length, ArrowRight:(index + 1) % tabs.length, Home:0, End:tabs.length - 1}[event.key];
    if (next === undefined) return;
    event.preventDefault();
    tabs[next].focus();
    showView(tabs[next].dataset.view);
  });
}
bench.addEventListener('change', event => {
  if (event.target.matches('[data-memory-page]')) {
    memoryPage = Math.min(Math.ceil(frame.memory.length/128)-1, Math.max(0,(parseInt(event.target.value,10)||1)-1));
    renderBench();
    return;
  }
});
bench.addEventListener('click', event => {
  const button = event.target.closest('[data-inspect-tab]');
  if (!button) return;
  inspectorTab = button.dataset.inspectTab;
  renderBench();
});

byId('assemble').addEventListener('click', () => { pause(); void motor('assemble'); });
byId('model').addEventListener('change', () => { pause(); void motor('assemble'); });
byId('reset').addEventListener('click', () => { pause(); void motor('reset'); });
byId('step').addEventListener('click', () => { pause(); void motor('step'); });
byId('play').addEventListener('click', () => timer === null ? startPlayback() : pause());
byId('speed').addEventListener('change', () => { if (timer !== null) startPlayback(); });
byId('finish').addEventListener('click', () => {
  pause();
  void motor('run');
});

for (const item of PROGRAMS) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'program-option';
  button.dataset.example = item.id;
  const title = document.createElement('strong');
  const description = document.createElement('small');
  title.textContent = item.title;
  description.textContent = item.description;
  button.append(title, description);
  button.addEventListener('click', () => { selectProgram(item); dialog.close(); });
  byId('program-options').append(button);
}
function openProgramDialog(forPair) {
  if (forPair) pausePair(); else pause();
  byId('dialog-title').textContent = forPair ? 'Cargar archivo para comparar' : 'Elegir programa';
  byId('program-options').hidden = forPair;
  byId('real-example').hidden = forPair;
  byId('import-target-field').hidden = !forPair;
  byId('import-target').value = 'both';
  byId('import-error').hidden = true;
  for (const button of dialog.querySelectorAll('[data-example]')) {
    button.setAttribute('aria-pressed', String(button.dataset.example === program.id));
  }
  dialog.showModal();
}
byId('choose-program').addEventListener('click', () => openProgramDialog(false));
byId('pair-import').addEventListener('click', () => openProgramDialog(true));
byId('real-example').addEventListener('click', async () => {
  try {
    const response = await fetch('/pipeline_raw.s');
    if (!response.ok) throw new Error('No se pudo abrir el ejemplo.');
    selectProgram({title:'pipeline_raw.s', file:'pipeline_raw.s', source:await response.text()});
    dialog.close();
  } catch (error) {
    byId('import-error').textContent = error.message;
    byId('import-error').hidden = false;
  }
});
byId('close-dialog').addEventListener('click', () => dialog.close());
dialog.addEventListener('click', event => {
  if (event.target !== dialog) return;
  const rect = dialog.getBoundingClientRect();
  if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
});
let pendingImport;
dialog.addEventListener('close', () => {
  pendingImport?.abort();
  byId('import-status').hidden = true;
});
byId('local-file').addEventListener('change', async event => {
  const file = event.target.files[0];
  if (!file) return;
  event.target.value = '';
  pendingImport?.abort();
  const request = new AbortController();
  pendingImport = request;
  const status = byId('import-status');
  const isC = /\.c$/i.test(file.name);
  byId('import-error').hidden = true;
  status.textContent = isC ? 'Compilando ' + file.name + ' para RISC-V…' : 'Leyendo archivo…';
  status.hidden = false;
  try {
    if (file.size > 1024 * 1024) throw new Error('Elegí un archivo de texto de hasta 1 MiB.');
    const source = await file.text();
    if (!source.trim() || source.includes('\0')) throw new Error('El archivo debe contener código en texto legible.');
    let next = {title:file.name, file:file.name, source};
    if (isC) {
      const response = await fetch('/api/uniciclo', {
        method:'POST', headers:{'Content-Type':'application/json'}, signal:request.signal,
        body:JSON.stringify({action:'compile', source}),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'No se pudo compilar el archivo C.');
      next = {title:file.name, file:file.name.replace(/\.c$/i, '.s'), source:result.assembly,
        cFile:file.name, cSource:source};
    }
    if (request.signal.aborted || !dialog.open) return;
    if (byId('import-target-field').hidden) selectProgram(next);
    else loadPairProgram(next, byId('import-target').value);
    dialog.close();
  } catch (error) {
    if (request.signal.aborted || !dialog.open) return;
    byId('import-error').textContent = (error.message || 'No se pudo leer el archivo.').replaceAll('<stdin>', () => file.name);
    byId('import-error').hidden = false;
  } finally {
    if (pendingImport === request) {
      pendingImport = null;
      status.hidden = true;
    }
  }
});

selectProgram(PROGRAMS[0]);
