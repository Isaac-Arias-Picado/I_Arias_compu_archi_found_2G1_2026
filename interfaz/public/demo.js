// Trazas precalculadas para la interfaz. Cada ejemplo describe sus efectos y
// el contenido de las etapas por ciclo, sin ensamblar ni ejecutar código.
export const MODELS = [
  { id: 'single', label: 'Uniciclo' },
  { id: 'multi', label: 'Multiciclo' },
  { id: 'stall', label: 'Segmentado con esperas' },
  { id: 'forward', label: 'Segmentado con adelantamiento' },
];

const examples = {
  dependencia: {
    title: 'Dependencia de datos',
    file: 'dependencia.s',
    description: 'Dos instrucciones consumen el resultado de la anterior y guardan la suma en memoria.',
    code: [
      { asm: 'addi x5, x0, 7', word: 0x00700293, register: [5, 7] },
      { asm: 'add x6, x5, x5', word: 0x00528333, register: [6, 14] },
      { asm: 'sw x6, 32(x0)', word: 0x02602023, store: [32, 14] },
    ],
    executed: [0, 1, 2],
    // Las columnas representan IF, ID, EX, MEM y WB, en ese orden.
    stall: [
      [0, null, null, null, null],
      [1, 0, null, null, null],
      [2, 1, 0, null, null],
      [2, 1, null, 0, null],
      [2, 1, null, null, 0],
      [null, 2, 1, null, null],
      [null, 2, null, 1, null],
      [null, 2, null, null, 1],
      [null, null, 2, null, null],
      [null, null, null, 2, null],
      [null, null, null, null, 2],
    ],
    forward: [
      [0, null, null, null, null],
      [1, 0, null, null, null],
      [2, 1, 0, null, null],
      [null, 2, 1, 0, null],
      [null, null, 2, 1, 0],
      [null, null, null, 2, 1],
      [null, null, null, null, 2],
    ],
    events: {
      stall: {
        3: 'Espera por x5 en ID',
        4: 'Espera por x5 en ID',
        6: 'Espera por x6 en ID',
        7: 'Espera por x6 en ID',
      },
      forward: { 4: 'Adelantamiento de x5 a la ALU', 5: 'Adelantamiento de x6 para la escritura en memoria' },
    },
  },
  control: {
    title: 'Salto condicional',
    file: 'salto.s',
    description: 'Un salto tomado descarta dos instrucciones antes de continuar en la etiqueta destino.',
    code: [
      { asm: 'beq x0, x0, destino', word: 0x00000663, target: 12 },
      { asm: 'addi x7, x0, 99', word: 0x06300393, register: [7, 99] },
      { asm: 'addi x7, x0, 1', word: 0x00100393, register: [7, 1] },
      { asm: 'addi x8, x0, 8', word: 0x00800413, register: [8, 8], label: 'destino' },
      { asm: 'addi x9, x0, 9', word: 0x00900493, register: [9, 9] },
    ],
    executed: [0, 3, 4],
    pipeline: [
      [0, null, null, null, null],
      [1, 0, null, null, null],
      [2, 1, 0, null, null],
      [3, null, null, 0, null],
      [4, 3, null, null, 0],
      [null, 4, 3, null, null],
      [null, null, 4, 3, null],
      [null, null, null, 4, 3],
      [null, null, null, null, 4],
    ],
  },
  carga: {
    title: 'Carga y uso inmediato',
    file: 'carga.s',
    description: 'La suma necesita el dato de una carga. Incluso con adelantamiento se inserta una espera.',
    code: [
      { asm: 'addi x7, x0, 9', word: 0x00900393, register: [7, 9] },
      { asm: 'sw x7, 32(x0)', word: 0x02702023, store: [32, 9] },
      { asm: 'lw x5, 32(x0)', word: 0x02002283, load: true, register: [5, 9] },
      { asm: 'addi x6, x5, 8', word: 0x00828313, register: [6, 17] },
    ],
    executed: [0, 1, 2, 3],
    stall: [
      [0, null, null, null, null],
      [1, 0, null, null, null],
      [2, 1, 0, null, null],
      [2, 1, null, 0, null],
      [2, 1, null, null, 0],
      [3, 2, 1, null, null],
      [null, 3, 2, 1, null],
      [null, 3, null, 2, 1],
      [null, 3, null, null, 2],
      [null, null, 3, null, null],
      [null, null, null, 3, null],
      [null, null, null, null, 3],
    ],
    forward: [
      [0, null, null, null, null],
      [1, 0, null, null, null],
      [2, 1, 0, null, null],
      [3, 2, 1, 0, null],
      [null, 3, 2, 1, 0],
      [null, 3, null, 2, 1],
      [null, null, 3, null, 2],
      [null, null, null, 3, null],
      [null, null, null, null, 3],
    ],
    events: {
      stall: {
        3: 'Espera por x7 en ID',
        4: 'Espera por x7 en ID',
        7: 'Espera por el dato de la carga en x5',
        8: 'Espera por el dato de la carga en x5',
      },
      forward: {
        4: 'Adelantamiento de x7 para la escritura en memoria',
        5: 'Espera de un ciclo por la carga en x5',
        7: 'Adelantamiento del dato cargado a la ALU',
      },
    },
    waitWithForward: [5],
  },
};

function sourceLine(instruction) {
  const line = '    ' + instruction.asm;
  return instruction.label ? instruction.label + ':\n' + line : line;
}

export const PROGRAMS = Object.entries(examples).map(([id, example]) => ({
  id,
  title: example.title,
  file: example.file,
  description: example.description,
  source: example.code.map(sourceLine).join('\n'),
}));

const phases = ['IF', 'ID', 'EX', 'MEM', 'WB'];
// Latencias ilustrativas en ns, únicamente para las métricas del prototipo.
const period = { single: 0.9, multi: 0.3, stall: 0.3, forward: 0.325 };

function initialFrame(example, model) {
  const memory = Array(64).fill(0);
  example.code.forEach((instruction, index) => {
    writeWord(memory, index * 4, instruction.word);
  });
  const names = model === 'single' ? ['EJECUCIÓN'] : phases;
  return {
    cycle: 0, time_ns: 0, pc: 0, instructions: 0, halted: false,
    regs: Array(32).fill(0), memory,
    stages: Object.fromEntries(names.map(name => [name, null])),
    active_modules: [], hazards: [],
  };
}

function writeWord(memory, address, value) {
  for (let byte = 0; byte < 4; byte++) {
    memory[address + byte] = (value >>> (8 * byte)) & 0xff;
  }
}

function schedule(example, model) {
  if (model === 'stall' || model === 'forward') {
    return example.pipeline ?? example[model];
  }
  if (model === 'single') return example.executed.map(index => [index]);
  return example.executed.flatMap(index => {
    const instruction = example.code[index];
    let steps = ['IF', 'ID', 'EX', 'WB'];
    if (instruction.load) steps = phases;
    if (instruction.store) steps = ['IF', 'ID', 'EX', 'MEM'];
    if (instruction.target !== undefined) steps = ['IF', 'ID', 'EX'];
    return steps.map(step => phases.map(name => name === step ? index : null));
  });
}

function describeCycle(previous, example, model, slots) {
  const cycle = previous.cycle + 1;
  const frame = {
    ...previous, cycle, time_ns: cycle * period[model],
    regs: [...previous.regs], memory: [...previous.memory], stages: {}, hazards: [],
  };
  const active = new Set();
  const single = model === 'single';
  const multi = model === 'multi';
  const names = single ? ['EJECUCIÓN'] : phases;
  names.forEach((name, slot) => {
    const index = slots[slot];
    const instruction = example.code[index];
    frame.stages[name] = instruction?.asm ?? null;
    if (!instruction) return;
    if (single || name === 'IF') {
      active.add('pc').add('imem');
      if (multi) active.add('ir');
      frame.pc = (index + 1) * 4;
    }
    if (single || name === 'ID') active.add('control').add('regs');
    if (single || name === 'EX') {
      active.add('alu');
      if (multi && instruction.target === undefined) active.add('aluout');
      if (instruction.target !== undefined) {
        active.add('pc').add('control');
        frame.pc = instruction.target;
        if (!single && !multi) {
          frame.hazards.push({ kind: 'control', label: 'Salto tomado: descartar IF e ID' });
          active.add('hazard');
        }
      }
    }
    if ((single || name === 'MEM') && instruction.store) {
      active.add('dmem');
      writeWord(frame.memory, ...instruction.store);
    }
    if ((single || name === 'MEM') && instruction.load) {
      active.add('dmem');
      if (multi) active.add('mdr');
    }
    if ((single || name === 'WB') && instruction.register) {
      active.add('regs').add('wb');
      const [register, value] = instruction.register;
      frame.regs[register] = value;
    }
    const multiStoreDone = multi && name === 'MEM' && instruction.store;
    const multiBranchDone = multi && name === 'EX' && instruction.target !== undefined;
    if (single || name === 'WB' || multiStoreDone || multiBranchDone) frame.instructions++;
  });
  const dataEvent = example.events?.[model]?.[cycle];
  if (dataEvent) {
    frame.hazards.push({ kind: 'data', label: dataEvent });
    active.add('hazard');
    if (model === 'forward' && !example.waitWithForward?.includes(cycle)) active.add('forward');
  }
  frame.active_modules = [...active];
  return frame;
}

export function getTrace(programId, modelId) {
  const example = Object.hasOwn(examples, programId) && examples[programId];
  if (!example || !Object.hasOwn(period, modelId)) {
    throw new RangeError('Programa o modelo de demostración desconocido.');
  }
  const frames = [initialFrame(example, modelId)];
  for (const slots of schedule(example, modelId)) {
    frames.push(describeCycle(frames.at(-1), example, modelId, slots));
  }
  frames.at(-1).halted = true;
  return frames;
}
