import { MODELS, PROGRAMS, getTrace } from './demo.js';
import { renderComparison, renderInspector, renderMetrics, renderHistory } from './views.js';

const byId = id => document.getElementById(id);
const bench = byId('bench-body');
const dialog = byId('program-dialog');
const historyKey = 'arquilab:comparaciones:v1';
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

const modelIds = ['stall', 'forward'];
let program = PROGRAMS[0];
let traces = [];
let cycle = 0;
let timer = null;
let state = 'ready';
let view = 'compare';
let inspectorTab = 'regs';
let inspectorSide = 0;
let history = readHistory();
let historyPersisted = true;

function readHistory() {
  try {
    const entries = JSON.parse(localStorage.getItem(historyKey) || '[]');
    if (!Array.isArray(entries)) return [];
    return entries.filter(entry => entry && typeof entry.title === 'string'
      && Array.isArray(entry.modelIds) && entry.modelIds.length === 2
      && Array.isArray(entry.frames) && entry.frames.length === 2
      && entry.frames.every(f => f && [f.cycle, f.time_ns, f.instructions].every(Number.isFinite))).slice(0, 10);
  } catch {
    return [];
  }
}

function currentFrames() {
  return traces.map(trace => trace[Math.min(cycle, trace.length - 1)]);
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

function resetRun() {
  stopTimer();
  traces = program.local ? [] : modelIds.map(id => getTrace(program.id, id));
  state = program.local ? 'local' : 'ready';
  cycle = 0;
  render();
}

function saveRun(frames) {
  const entry = {
    at: new Date().toISOString(),
    title: program.title,
    modelIds: [...modelIds],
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

// Cada modelo se queda en su último estado cuando termina antes que el otro.
function advance() {
  if (program.local || state === 'done') return false;
  cycle++;
  const frames = currentFrames();
  if (frames.every(frame => frame.halted)) {
    stopTimer();
    state = 'done';
    saveRun(frames);
    return false;
  }
  const breakpoint = byId('breakpoint').value;
  const hit = frames.some(frame => frame.cycle === cycle && frame.hazards.some(event => breakpoint === 'any' || event.kind === breakpoint));
  if (hit) {
    stopTimer();
    state = 'hazard';
    return false;
  }
  state = timer === null ? 'paused' : 'running';
  return true;
}

function startPlayback() {
  stopTimer();
  timer = window.setInterval(() => {
    advance();
    render();
  }, Number(byId('speed').value));
  state = 'running';
  updateControls();
}

function updateControls() {
  const unavailable = program.local || state === 'done';
  for (const id of ['step', 'play', 'finish']) byId(id).disabled = Boolean(unavailable);
  for (const id of ['speed', 'breakpoint', 'reset']) byId(id).disabled = Boolean(program.local);
  const playing = timer !== null;
  byId('play').innerHTML = icon(playing ? 'pause' : 'play') + '<span>' + (playing ? 'Pausar' : 'Reproducir') + '</span>';
  const names = {ready:'Listo para iniciar', paused:'En pausa', running:'En reproducción', hazard:'Pausa por riesgo', done:'Comparación finalizada', local:'Vista previa del archivo'};
  const label = state === 'done' && !historyPersisted ? 'Finalizada · historial solo en esta sesión' : names[state];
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
  note.textContent = 'Vista previa local. Para comparar procesadores, elegí un programa de demostración.';
  source.textContent = program.source;
  box.append(title, note, source);
  bench.replaceChildren(box);
}

function renderBench() {
  if (program.local) {
    showLocalSource();
    return;
  }
  // Al refrescar por ciclo, mantener el foco en el control equivalente.
  const focused = bench.contains(document.activeElement) ? document.activeElement : null;
  const target = focused?.matches('[data-model-slot]') ? '[data-model-slot="' + focused.dataset.modelSlot + '"]'
    : focused?.matches('[data-inspect-side]') ? '[data-inspect-side="' + focused.dataset.inspectSide + '"]'
    : focused?.matches('[data-inspect-tab]') ? '[data-inspect-tab="' + focused.dataset.inspectTab + '"]' : null;
  const context = {models: MODELS, modelIds, frames: currentFrames(), program, tab: inspectorTab, side: inspectorSide};
  if (view === 'compare') bench.innerHTML = renderComparison(context);
  if (view === 'inspect') bench.innerHTML = renderInspector(context);
  if (view === 'metrics') bench.innerHTML = renderMetrics(context);
  if (target) bench.querySelector(target)?.focus({preventScroll:true});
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
    tab.disabled = Boolean(program.local && !selected);
  }
  bench.setAttribute('aria-labelledby', 'tab-' + view);
  renderBench();
}

function showPreview() {
  byId('program-name').textContent = program.title;
  byId('preview-file').textContent = program.file;
  const lines = program.source.split(/\r?\n/, 3).map((line, i) => {
    const row = document.createElement('div');
    row.className = 'asm-line';
    const number = document.createElement('span');
    number.className = 'line-index';
    number.textContent = String(i + 1).padStart(2, '0');
    const code = document.createElement('code');
    const trimmed = line.trim();
    const mnemonic = trimmed.match(/^\S+/)?.[0] || '';
    const token = document.createElement('b');
    token.textContent = mnemonic;
    code.append(token, document.createTextNode(trimmed.slice(mnemonic.length)));
    row.append(number, code);
    return row;
  });
  byId('preview-lines').replaceChildren(...lines);
}

function selectProgram(next) {
  program = next;
  inspectorTab = 'regs';
  view = program.local ? 'inspect' : 'compare';
  showPreview();
  resetRun();
  showView(view);
}

function changePage(page) {
  pause();
  byId('sim-page').hidden = page !== 'sim';
  byId('history-page').hidden = page !== 'history';
  for (const button of document.querySelectorAll('[data-page]')) {
    if (button.dataset.page === page) button.setAttribute('aria-current', 'page');
    else button.removeAttribute('aria-current');
  }
  if (page === 'history') byId('history-body').innerHTML = renderHistory({models:MODELS, entries:history});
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
bench.addEventListener('pointerdown', event => {
  if (event.target.closest('[data-model-slot]')) pause();
});
bench.addEventListener('change', event => {
  const select = event.target.closest('[data-model-slot]');
  if (!select) return;
  modelIds[Number(select.dataset.modelSlot)] = select.value;
  resetRun();
});
bench.addEventListener('click', event => {
  const button = event.target.closest('[data-inspect-tab], [data-inspect-side]');
  if (!button) return;
  if (button.hasAttribute('data-inspect-tab')) inspectorTab = button.dataset.inspectTab;
  else inspectorSide = Number(button.dataset.inspectSide);
  renderBench();
});

byId('reset').addEventListener('click', resetRun);
byId('step').addEventListener('click', () => { pause(); advance(); render(); });
byId('play').addEventListener('click', () => timer === null ? startPlayback() : pause());
byId('speed').addEventListener('change', () => { if (timer !== null) startPlayback(); });
byId('finish').addEventListener('click', () => {
  pause();
  while (advance()) { /* Recorrer la traza hasta un riesgo seleccionado o el final. */ }
  render();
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
byId('choose-program').addEventListener('click', () => {
  pause();
  byId('import-error').hidden = true;
  for (const button of dialog.querySelectorAll('[data-example]')) {
    button.setAttribute('aria-pressed', String(button.dataset.example === program.id));
  }
  dialog.showModal();
});
byId('close-dialog').addEventListener('click', () => dialog.close());
dialog.addEventListener('click', event => {
  if (event.target !== dialog) return;
  const rect = dialog.getBoundingClientRect();
  if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
});
byId('local-file').addEventListener('change', async event => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    if (file.size > 1024 * 1024) throw new Error('Elegí un archivo de texto de hasta 1 MiB.');
    const source = await file.text();
    if (!source.trim() || source.includes('\0')) throw new Error('Elegí un archivo de ensamblador con texto legible.');
    selectProgram({local:true, title:file.name, file:file.name, source});
    dialog.close();
  } catch (error) {
    byId('import-error').textContent = error.message || 'No se pudo leer el archivo.';
    byId('import-error').hidden = false;
  } finally {
    event.target.value = '';
  }
});

showPreview();
resetRun();
