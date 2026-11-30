import { PROGRAMS, LIVE_MODELS, verifyProcessor } from './programs.js';
import { MODELS, PROGRAMS as DEMOS, getTrace } from './demo.js';
import { renderComparison, renderMetrics } from './views.js';

const el = id => document.getElementById('pair-' + id);
const liveIds = ['single','stall'];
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
  const done = frames.length !== 2 || frames.every(f => f.halted);
  for (const control of el('page').querySelectorAll('select,button')) control.disabled = busy;
  el('run').disabled = el('step').disabled = busy || done;
}

async function liveFrame(i,action) {
  if (action !== 'assemble' && frames[i]?.halted) return frames[i];
  const response = await fetch('/api/uniciclo',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({action, session:sessions[i], model:liveIds[i], source:action === 'assemble' ? choices[i].source : undefined})});
  const data = await response.json();
  if (!response.ok) throw Error('Procesador ' + 'AB'[i] + ': ' + (data.error || 'Error del motor'));
  verifyProcessor(liveIds[i], data.frame);
  sessions[i] = data.session;
  const aliases = {regfile:'regs',writeback:'wb'};
  data.frame.active_modules = data.frame.active_modules.map(name => aliases[name] || name);
  return data.frame;
}

async function execute(action) {
  if (busy) return;
  busy = true;
  draw();
  try {
    if (isLive()) {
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
  } catch (err) {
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
el('step').onclick = () => execute('step');
el('run').onclick = () => execute('run');
el('reset').onclick = () => execute('assemble');

export function openPair(current) {
  if (!programs.includes(current)) programs.push(current);
  if (!initialized) {
    initialized = true;
    choices = [current, current];
    updateOptions();
    void execute('assemble');
  } else if (!busy) updateOptions();
}
