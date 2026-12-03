const modelsInSpanish = {
  single: 'Uniciclo',
  multi: 'Multiciclo',
  stall: 'Segmentado con esperas',
  forward: 'Segmentado con adelantamiento',
};

const stageLabels = {
  IF: 'Búsqueda', ID: 'Decodificación', EX: 'Ejecución',
  MEM: 'Memoria', WB: 'Escritura', EJECUCIÓN: 'Ejecución', EJECUCION: 'Ejecución',
};

const registerAliases = [
  'zero', 'ra', 'sp', 'gp', 'tp', 't0', 't1', 't2', 's0/fp', 's1',
  'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7', 's2', 's3', 's4',
  's5', 's6', 's7', 's8', 's9', 's10', 's11', 't3', 't4', 't5', 't6',
];

const numberFormat = new Intl.NumberFormat('es-CR', { maximumFractionDigits: 3 });
const dateFormat = new Intl.DateTimeFormat('es-CR', {
  day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit',
});

function esc(value) {
  return String(value ?? '').replace(/[&<>"']/g, char => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[char]);
}

function hex(value, digits = 8) {
  return (value >>> 0).toString(16).toUpperCase().padStart(digits, '0');
}

function sideName(side) {
  return side === 0 ? 'A' : 'B';
}

function icon(name) {
  const paths = {
    chip: '<rect x="5" y="5" width="14" height="14" rx="3"/><rect x="9" y="9" width="6" height="6" rx="1"/><path d="M8 2v3m8-3v3M8 19v3m8-3v3M2 8h3m-3 8h3m14-8h3m-3 8h3"/>',
    risk: '<path d="m10.6 4.4-8 13.9A1.8 1.8 0 0 0 4.2 21h15.6a1.8 1.8 0 0 0 1.6-2.7l-8-13.9a1.6 1.6 0 0 0-2.8 0Z"/><path d="M12 9v4m0 3v.5"/>',
    history: '<path d="M3 11a9 9 0 1 1 2.6 7M3 5v6h6m3-4v5l3 2"/>',
  };
  return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name]}</svg>`;
}

function chip(side) {
  return `<span class="av-side av-side-${side}">${sideName(side)}</span>`;
}

// The schematic shows functional blocks, not the electrical pinout. Paths stay visible at rest.
function diagram(model, frame, side) {
  const active = new Set(frame.active_modules);
  const nodeClass = key => `av-component${active.has(key) ? ' is-on' : ''}`;
  const markerId = `av-end-${side}`;
  function block(key, label, x, y, width, height, glyph = '') {
    const cx = x + width / 2;
    const cy = y + height / 2 + (glyph ? 9 : 3.6);
    return `<g class="${nodeClass(key)}"><rect class="av-node" x="${x}" y="${y}" width="${width}" height="${height}" rx="3"/>${glyph}
      <text class="av-node-label" x="${cx}" y="${cy}" text-anchor="middle">${label}</text></g>`;
  }
  function bus(path, directed = false, dashed = false) {
    return `<path class="av-bus${dashed ? ' av-control-bus' : ''}" d="${path}"${directed ? ` marker-end="url(#${markerId})"` : ''}/>`;
  }
  function bankGlyph(cx) {
    return `<path class="av-chip-lines" d="M${cx-7} 71h14m-14 3h14"/>`;
  }
  const multi = model === 'multi';
  const pipeline = model === 'stall' || model === 'forward';
  const secondary = multi
    ? block('ir', 'IR', 136, 47, 24, 16) + block('aluout', 'ALUOut', 302, 47, 49, 16)
      + block('mdr', 'MDR', 351, 112, 38, 17)
    : pipeline
      ? [58, 149, 244, 330].map(x => `<rect class="av-latch" x="${x}" y="72" width="4" height="26" rx="1"/>`).join('')
      : '';
  const controlBlocks = [block('control', 'Control', 63, 16, 68, 20)];
  if (pipeline) controlBlocks.push(block('hazard', 'Riesgos', 161, 16, 71, 20));
  if (model === 'forward') controlBlocks.push(block('forward', 'Adelantamiento', 265, 16, 106, 20));
  const datapath = multi
    ? bus('M129 81h4V55h2', true) + bus('M160 55h2v26h2', true) +
      bus('M308 85h9V65h9v-2', true) + bus('M351 55h27v9', true) +
      bus('M357 55v-9h56v87h-94v-12', true)
    : bus('M129 81h35', true) + bus('M306 85h40', true) + bus('M319 85v36');
  const name = modelsInSpanish[model] || model;
  return `<svg class="av-datapath" viewBox="0 0 420 195" role="img" aria-label="Camino de datos de ${esc(name)}">
    <defs><marker id="${markerId}" markerWidth="6" markerHeight="6" refX="4" refY="3" orient="auto"><path d="M0 0L5 3L0 6Z" fill="var(--av-wire)"/></marker></defs>
    ${bus('M39 81H72', true)}${datapath}
    ${bus('M222 78h36', true)}${bus('M222 93h35', true)}
    ${bus('M376 103v18H197v-15', true)}
    ${bus('M102 65V38', true, true)}${bus('M63 26H25v40', true, true)}
    ${bus('M131 26h16v15h126v26', true, true)}
    ${pipeline ? bus('M197 64V38', true, true) + bus('M161 26h-28', true, true) : ''}
    ${model === 'forward' ? bus('M319 85V38', true, true) + bus('M283 36v31', true, true) : ''}
    ${bus('M99 102v20', true)}${bus('M132 132h13v-24h101v-10h16', true)}
    ${bus('M132 85h7v84h24', true)}${bus('M231 169h26', true)}
    ${bus('M309 169h18v-38h-41', true)}${bus('M271 130v21h-73v5', true)}
    ${block('immgen', 'ImmGen', 66, 122, 66, 20)}
    ${block('fregfile', 'Regs. FP', 163, 157, 68, 24)}
    ${block('fpu', 'FPU', 258, 157, 51, 24)}
    ${secondary}${controlBlocks.join('')}
    ${block('pc', 'PC', 7, 68, 34, 29)}
    ${block('imem', 'Instr.', 75, 65, 55, 37, bankGlyph(102))}
    ${block('regs', 'Registros', 166, 64, 65, 40, bankGlyph(198))}
    <g class="${nodeClass('alu')}"><path class="av-node" d="M261 66l37 7 10 12-10 12-37 7 7-19Z"/><text class="av-node-label" x="284" y="89" text-anchor="middle">ALU</text></g>
    ${block('dmem', 'Datos', 348, 65, 60, 38, bankGlyph(378))}
    ${block('wb', 'WB', 258, 113, 29, 16)}
    <text class="av-bus-label" x="203" y="144">Escritura en registros</text>
    </svg>`;
}

function stageList(model, frame) {
  const entries = Object.entries(frame.stages);
  if (model === 'single') {
    const instruction = entries[0]?.[1];
    return `<div class="av-current-instruction"><span>Instrucción</span><code>${esc(instruction || 'Sin ejecutar')}</code></div>`;
  }
  return `<div class="av-stages">${entries.map(([stage, instruction]) => {
    const name = stageLabels[stage] || stage;
    const tag = name.toUpperCase() === stage ? 'EX' : stage;
    return `<div class="av-stage${instruction ? ' av-stage-on' : ''}">
      <span class="av-stage-tag" title="${esc(name)}">${esc(tag)}</span>
      <span class="av-stage-name">${esc(name)}</span>
      <code class="av-stage-inst" aria-label="${esc(instruction || 'Etapa vacía')}">${esc(instruction || '—')}</code>
    </div>`;
  }).join('')}</div>`;
}

function processorPanel(models, modelIds, frames, side) {
  const frame = frames[side];
  const chosen = modelIds[side];
  const options = models.map(model => `<option value="${esc(model.id)}" ${model.id === chosen ? 'selected' : ''}>${esc(model.label)}</option>`).join('');
  const hazards = frame.hazards.map(hazard => esc(hazard.label)).join(' · ');
  return `<article class="av-panel av-model av-side-${side}" aria-label="Procesador ${sideName(side)}">
    <div class="av-model-head">
      <div class="av-model-id"><span class="av-model-icon">${icon('chip')}</span><label for="av-model-${side}">Procesador ${sideName(side)}</label></div>
      <select id="av-model-${side}" class="av-model-select" data-model-slot="${side}" aria-label="Modelo del procesador ${sideName(side)}">${options}</select>
    </div>
    <figure class="av-figure">
      ${diagram(chosen, frame, side)}
      <figcaption class="av-diagram-legend"><span><i class="av-key av-key-on"></i>Activo</span><span><i class="av-key"></i>Inactivo</span></figcaption>
    </figure>
    <div class="av-state"><span>Ciclo <b>${frame.cycle}</b></span><span>Tiempo <b>${numberFormat.format(frame.time_ns)} ns</b></span><span>PC <b>0x${hex(frame.pc)}</b></span>${frame.halted ? '<span class="av-finished">Finalizado</span>' : ''}</div>
    ${stageList(chosen, frame)}
    <div class="av-hazards${hazards ? ' av-has-risk' : ''}">${icon('risk')}<span>${hazards || 'Sin riesgos en este ciclo'}</span></div>
  </article>`;
}

export function renderComparison({models, modelIds, frames}) {
  return `<div class="av-comparison">${[0, 1].map(side => processorPanel(models, modelIds, frames, side)).join('')}</div>`;
}

function registerView(frame) {
  return `<dl class="av-registers">${frame.regs.map((value, i) =>
    `<div class="av-register"><dt><b>x${i}</b><span>${registerAliases[i] || ''}</span></dt><dd>0x${hex(value)}</dd></div>`
  ).join('')}</dl>`;
}

function memoryView(memory, start = 0, end = memory.length) {
  const columns = 8;
  const rows = [];
  for (let offset = start; offset < end; offset += columns) {
    const bytes = Array.from({length: columns}, (_, i) => {
      const address = offset + i;
      return address < memory.length
        ? `<td class="${memory[address] ? 'av-nonzero' : ''}" title="0x${hex(address)} · ${memory[address]} decimal">${hex(memory[address], 2)}</td>`
        : '<td aria-label="Fuera de memoria">—</td>';
    }).join('');
    rows.push(`<tr><th scope="row">0x${hex(offset)}</th>${bytes}</tr>`);
  }
  return `<div class="av-scroll av-mem-scroll"><table class="av-table av-memory"><caption>Memoria en bytes · de 0x00000000 a 0x${hex(Math.max(memory.length - 1, 0))}</caption><thead><tr><th scope="col">Dirección</th>${Array.from({length: columns}, (_, i) => `<th scope="col">+${i}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>`;
}

function codeView(program) {
  return `<div class="av-source"><div class="av-file">${esc(program.file || program.title)}</div>
    <ol>${program.source.trimEnd().split(/\r?\n/).map(line => `<li><code>${esc(line) || ' '}</code></li>`).join('')}</ol></div>`;
}

export function renderInspector({frames, program, tab, side}) {
  const selectedSide = Number(side);
  const tabs = {regs: 'Registros', memory: 'Memoria', code: 'Código fuente'};
  const controls = Object.entries(tabs).map(([key, label]) =>
    `<button type="button" data-inspect-tab="${key}" aria-pressed="${tab === key}">${label}</button>`
  ).join('');
  const sides = [0, 1].map(i => `<button type="button" class="av-side-${i}" data-inspect-side="${i}" aria-pressed="${i === selectedSide}">Procesador ${sideName(i)}</button>`).join('');
  const content = tab === 'code' ? codeView(program) : tab === 'memory' ? memoryView(frames[selectedSide].memory) : registerView(frames[selectedSide]);
  return `<div class="av-panel av-inspector"><div class="av-inspector-bar">
    <div class="av-tabs" role="group" aria-label="Vista del inspector">${controls}</div>
    ${tab === 'code' ? '' : `<div class="av-side-toggle" role="group" aria-label="Procesador del inspector">${sides}</div>`}
    </div>${content}</div>`;
}

function cpi(frame) {
  return frame.instructions ? numberFormat.format(frame.cycle / frame.instructions) : '—';
}

export function renderMetrics({models, modelIds, frames}) {
  const rows = [
    ['Ciclos', f => numberFormat.format(f.cycle)],
    ['Tiempo simulado', f => `${numberFormat.format(f.time_ns)} ns`],
    ['Instrucciones completadas', f => numberFormat.format(f.instructions)],
    ['Ciclos por instrucción (CPI)', cpi],
  ];
  return `<div class="av-panel av-scroll"><table class="av-table av-metrics"><thead><tr><th scope="col">Métrica</th>
    ${modelIds.map((id, side) => `<th scope="col">${chip(side)} <span>${esc(models.find(m => m.id === id)?.label || id)}</span></th>`).join('')}
    </tr></thead><tbody>${rows.map(([label, value]) => `<tr><th scope="row">${label}</th>${frames.map(f => `<td>${value(f)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}

export function renderHistory({models, entries}) {
  if (!entries.length) {
    return `<div class="av-panel av-empty"><span class="av-empty-icon">${icon('history')}</span><strong>Aún no hay ejecuciones completas</strong><p>Completá una ejecución para guardar sus resultados aquí.</p></div>`;
  }
  function modelName(id) {
    return esc(models.find(model => model.id === id)?.label || id);
  }
  return `<div class="av-panel av-scroll"><table class="av-table av-history"><thead><tr><th scope="col">Programa</th><th scope="col">Procesador</th><th scope="col">Ciclos</th><th scope="col">Tiempo</th><th scope="col">Instrucciones</th><th scope="col">CPI</th></tr></thead>
    ${entries.slice(0, 10).map(entry => {
      const date = new Date(entry.at);
      return `<tbody>${entry.frames.map((f, side) => `<tr>
        ${side === 0 ? `<th class="av-run-name" scope="rowgroup" rowspan="${entry.frames.length}">${esc(entry.title)}<small>${Number.isNaN(date.valueOf()) ? '' : dateFormat.format(date)}</small></th>` : ''}
        <th scope="row">${chip(side)} ${modelName(entry.modelIds[side])}</th><td>${numberFormat.format(f.cycle)}</td><td>${numberFormat.format(f.time_ns)} ns</td><td>${numberFormat.format(f.instructions)}</td><td>${cpi(f)}</td></tr>`).join('')}</tbody>`;
    }).join('')}</table></div>`;
}

export function renderLive({frame, program, view, tab, page, model}) {
  if (view === 'compare') {
    const names = {regfile:'regs', writeback:'wb'};
    const active = frame.active_modules.map(name => names[name] || name);
    const display = {...frame, active_modules:active};
    const risks = frame.hazards.map(event => esc(event.label)).join(' · ');
    return `<article class="av-panel av-model av-side-0 av-live-model"><div class="av-model-head"><h3>Procesador ${modelsInSpanish[model].toLowerCase()}</h3></div>
      <figure class="av-figure">${diagram(model,display,0)}</figure>
      <div class="av-state"><span>Ciclo <b>${frame.cycle}</b></span><span>Tiempo <b>${numberFormat.format(frame.time_ns)} ns</b></span><span>PC <b>0x${hex(frame.pc)}</b></span></div>
      ${stageList(model, frame)}
      ${(model === 'stall' || model === 'forward') ? `<div class="av-hazards${risks ? ' av-has-risk' : ''}">${icon('risk')}<span>${risks || 'Sin riesgos en este ciclo'}</span></div>` : ''}
      <div class="av-active-modules"><span>Módulos activos</span><ul>${(frame.active_modules.length ? frame.active_modules : ['Ninguno']).map(name => '<li>' + esc(name) + '</li>').join('')}</ul></div></article>`;
  }
  if (view === 'metrics') return renderMetrics({models:[{id:model,label:modelsInSpanish[model]}],modelIds:[model],frames:[frame]});
  const tabs = {regs:'Registros',fp:'Registros flotantes',memory:'Memoria',code:'Código fuente'};
  if (program.cFile) {
    tabs.code = 'Ensamblador';
    tabs.c = 'C original';
  }
  const buttons = Object.entries(tabs).map(([id,label]) => `<button data-inspect-tab="${id}" aria-pressed="${tab === id}">${label}</button>`).join('');
  let content;
  if (tab === 'memory') {
    const pages = Math.ceil(frame.memory.length / 128);
    content = `<label>Página (128 bytes) <input type="number" data-memory-page min="1" max="${pages}" value="${page+1}"> de ${pages}</label>`
      + memoryView(frame.memory,page*128,Math.min((page+1)*128,frame.memory.length));
  } else if (tab === 'fp') {
    content = '<dl class="av-registers">' + frame.fregs.map((bits,i)=>`<div class="av-register"><dt>f${i}</dt><dd>0x${esc(bits)}</dd></div>`).join('') + '</dl>';
  } else if (tab === 'c' && program.cFile) {
    content = codeView({file:program.cFile, source:program.cSource});
  } else content = tab === 'code' ? codeView(program) : registerView(frame);
  return `<section class="av-panel av-inspector"><div class="av-inspector-bar"><div class="av-tabs">${buttons}</div></div>${content}</section>`;
}
