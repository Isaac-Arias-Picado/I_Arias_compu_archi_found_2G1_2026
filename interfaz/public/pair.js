import { PROGRAMS, LIVE_MODELS, verifyProcessor } from './programs.js';
import { MODELS, PROGRAMS as DEMOS, getTrace } from './demo.js';
import { renderComparison, renderMetrics, renderLive } from './views.js';

const el = id => document.getElementById('pair-' + id);
const liveIds = ['stall','forward'];
const sides = [0, 1];
const sessions = [null, null];
let programs = [...PROGRAMS];
let choices = [PROGRAMS[0], PROGRAMS[2]];
let demoIds = ['stall','forward'];
let demo = DEMOS[0];
let frames = [];
let cycle = 0;
let busy = false;
let initialized = false;
let playback = null;
let onFinished;
let inspectTab = 'regs';
let memoryPage = 0;

for (const [target, source] of [['speed','speed'], ['risk','risk-filter']]) {
  el(target).replaceChildren(...Array.from(document.getElementById(source).options, option => option.cloneNode(true)));
}
export function pausePair() {
  clearInterval(playback);
  playback = null;
  el('play').textContent = 'Reproducir';
}

function drawInspector() {
  const side = Number(el('side').value);
  if (!isLive() || !frames[side] || !el('inspector').open) return;
  el('inspection').innerHTML = renderLive({frame:frames[side],program:choices[side],
    view:'inspect',tab:inspectTab,page:memoryPage,model:liveIds[side]});
}

function isLive() { return el('mode').value === 'live'; }

function selector(label, options, value, change) {
  const group = document.createElement('label');
  group.className = 'control-group';
  group.textContent = label;
  const select = document.createElement('select');
  options.forEach((program, index) => select.add(new Option(program.title, index)));
  select.selectedIndex = options.indexOf(value);
  select.onchange = () => { change(options[select.selectedIndex]); void execute('assemble'); };
  group.append(select);
  return group;
}

function updateOptions() {
  el('import').hidden = !isLive();
  const fields = isLive() ? sides.map(i => selector('Programa ' + 'AB'[i], programs, choices[i], p => { choices[i] = p; }))
    : [selector('Programa compartido', DEMOS, demo, p => { demo = p; })];
  el('options').replaceChildren(...fields);
}

function draw() {
  const ids = isLive() ? liveIds : demoIds;
  const context = {models:isLive() ? LIVE_MODELS : MODELS,modelIds:ids,frames};
  if (frames.length === 2) {
    el('body').innerHTML = renderComparison(context);
    el('metrics').innerHTML = renderMetrics(context);
    if (isLive()) {
      for (const i of sides) {
        const card = el('body').querySelectorAll('article')[i];
        const result = document.createElement('p');
        result.className = 'av-hazards';
        result.textContent = choices[i].file + ' · a0 = ' + frames[i].regs[10] + (frames[i].fault ? ' · ' + frames[i].fault : '');
        card.append(result);
      }
    }
  } else {
    el('body').replaceChildren();
    el('metrics').replaceChildren();
  }
  el('inspector').hidden = !isLive() || frames.length !== 2;
  el('risk-field').hidden = !isLive() || !liveIds.some(id => id === 'stall' || id === 'forward');
  drawInspector();
  const done = frames.length !== 2 || frames.every(f => f.halted);
  for (const control of el('page').querySelectorAll('select,button')) control.disabled = busy;
  el('play').disabled = el('run').disabled = el('step').disabled = busy || done;
}

async function liveFrame(i,action) {
  if (action !== 'assemble' && frames[i]?.halted) return frames[i];
  const response = await fetch('/api/uniciclo',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({action, session:sessions[i], model:liveIds[i], source:action === 'assemble' ? choices[i].source : undefined})});
  const data = await response.json();
  if (!response.ok) throw Error('Procesador ' + 'AB'[i] + ': ' + (data.error || 'Error del motor'));
  return unpack(i, data);
}

function unpack(i, data) {
  verifyProcessor(liveIds[i], data.frame);
  data.frame.memory = Uint8Array.from(atob(data.frame.memory), c => c.charCodeAt(0));
  sessions[i] = data.session;
  const aliases = {regfile:'regs',writeback:'wb'};
  data.frame.active_modules = data.frame.active_modules.map(name => aliases[name] || name);
  return data.frame;
}

async function execute(action) {
  if (busy) return;
  if (action !== 'step') pausePair();
  if (action === 'assemble') { memoryPage = 0; inspectTab = 'regs'; }
  busy = true;
  draw();
  try {
    const filter = el('risk-field').hidden ? 'off' : el('risk').value;
    if (isLive() && action === 'run') {
      const response = await fetch('/api/uniciclo', {method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({action:'run_pair',sessions,stop_on:filter})});
      const data = await response.json();
      if (!response.ok) throw Error(data.error || 'No se pudo completar la comparación.');
      frames = data.results.map((item, i) => unpack(i, item));
    } else if (isLive()) {
      const results = await Promise.allSettled(sides.map(i => liveFrame(i,action)));
      const failure = results.find(r => r.status === 'rejected');
      if (failure) throw failure.reason;
      frames = results.map(r => r.value);
    } else {
      const traces = demoIds.map(id => getTrace(demo.id,id));
      const last = Math.max(...traces.map(t => t.length - 1));
      cycle = action === 'assemble' ? 0 : action === 'run' ? last : Math.min(cycle + 1,last);
      frames = traces.map(t => t[Math.min(cycle,t.length - 1)]);
    }
    el('status').textContent = isLive() ? 'Dos instancias independientes del simulador en Python.' : 'Demostración con trazas precalculadas del mismo programa.';
    if (frames.every(frame => frame.halted)) {
      pausePair();
      if (isLive() && frames.every(frame => !frame.fault)) {
        const persisted = onFinished(choices, liveIds, frames);
        el('status').textContent = persisted ? 'Comparación guardada en el historial.' : 'Comparación guardada en esta sesión.';
      }
    } else if (isLive() && frames.some(frame => !frame.halted && frame.hazards.some(e => filter === 'any' || filter === e.kind || filter === e.resolution))) {
      pausePair();
      el('status').textContent = 'Pausa por riesgo. Podés inspeccionar ambos procesadores.';
    }
  } catch (err) {
    pausePair();
    frames = [];
    el('status').textContent = err.message + ' · Usá Reiniciar para volver a ensamblar.';
  } finally { busy = false; draw(); }
}

el('body').addEventListener('change', e => {
  if (!e.target.hasAttribute('data-model-slot')) return;
  (isLive() ? liveIds : demoIds)[Number(e.target.dataset.modelSlot)] = e.target.value;
  void execute('assemble');
});
el('mode').onchange = () => { frames = []; updateOptions(); void execute('assemble'); };
el('step').onclick = () => { pausePair(); void execute('step'); };
function play() {
  playback = setInterval(() => execute('step'), Number(el('speed').value));
  el('play').textContent = 'Pausar';
}
el('play').onclick = () => playback === null ? play() : pausePair();
el('speed').onchange = () => { if (playback !== null) { pausePair(); play(); } };
el('inspector').ontoggle = drawInspector;
el('side').onchange = () => { inspectTab = 'regs'; memoryPage = 0; drawInspector(); };
el('inspection').onclick = event => {
  const button = event.target.closest('[data-inspect-tab]');
  if (button) { inspectTab = button.dataset.inspectTab; drawInspector(); }
};
el('inspection').onchange = event => {
  if (event.target.matches('[data-memory-page]')) {
    const pages = Math.ceil(frames[Number(el('side').value)].memory.length / 128);
    memoryPage = Math.min(pages - 1, Math.max(0, (parseInt(event.target.value,10) || 1) - 1));
    drawInspector();
  }
};
el('run').onclick = () => execute('run');
el('reset').onclick = () => execute('assemble');

export function loadPairProgram(program, target) {
  programs.push(program);
  for (const side of sides) {
    if (target === 'both' || Number(target) === side) choices[side] = program;
  }
  updateOptions();
  void execute('assemble');
}

export function openPair(current, finished) {
  onFinished = finished;
  if (!programs.includes(current)) programs.push(current);
  if (!initialized) {
    initialized = true;
    choices = [current, current];
    updateOptions();
    void execute('assemble');
  } else if (!busy) updateOptions();
}
