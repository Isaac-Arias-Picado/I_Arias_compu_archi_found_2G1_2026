import test from 'node:test';
import assert from 'node:assert/strict';
import { getTrace, MODELS, PROGRAMS } from '../public/demo.js';

test('los cuatro modelos parten en reposo y terminan cada ejemplo con el mismo estado', () => {
  for (const program of PROGRAMS) {
    const reference = getTrace(program.id, 'single').at(-1);
    for (const model of MODELS) {
      const frames = getTrace(program.id, model.id);
      const last = frames.at(-1);
      assert.equal(frames[0].cycle, 0);
      assert.equal(frames[0].time_ns, 0);
      assert.equal(frames[0].pc, 0);
      assert.equal(frames[0].instructions, 0);
      assert.ok(Object.values(frames[0].stages).every(value => value === null));
      assert.deepEqual(frames[0].active_modules, []);
      assert.deepEqual(frames[0].hazards, []);
      assert.equal(last.halted, true);
      assert.equal(last.instructions, program.id === 'carga' ? 4 : 3);
      assert.equal(last.pc, reference.pc);
      assert.deepEqual(last.regs, reference.regs);
      assert.deepEqual(last.memory, reference.memory);
      frames.forEach((frame, cycle) => {
        assert.equal(frame.cycle, cycle);
        assert.equal(frame.halted, cycle === frames.length - 1);
        assert.equal(frame.regs[0], 0);
        assert.ok(frame.memory.every(byte => byte >= 0 && byte < 256));
      });
    }
  }
});

test('la carga utiliza MDR en multiciclo y exige una espera incluso con adelantamiento', () => {
  const multi = getTrace('carga', 'multi');
  assert.ok(multi.some(frame => frame.active_modules.includes('mdr')));
  const fast = getTrace('carga', 'forward');
  assert.equal(fast[5].hazards[0].kind, 'data');
  assert.equal(fast[5].active_modules.includes('forward'), false);
  assert.equal(fast[6].stages.EX, null);
  assert.equal(fast[7].active_modules.includes('forward'), true);
  assert.equal(fast[4].memory[32], 0);
  assert.equal(fast[5].memory[32], 9);
  assert.equal(fast.at(-1).regs[5], 9);
  assert.equal(fast.at(-1).regs[6], 17);
});

test('las esperas y el adelantamiento tienen resultados iguales con distintos tiempos de retiro', () => {
  const slow = getTrace('dependencia', 'stall');
  const fast = getTrace('dependencia', 'forward');
  assert.equal(slow.at(-1).cycle, 11);
  assert.equal(fast.at(-1).cycle, 7);
  assert.equal(fast[4].hazards[0].kind, 'data');
  assert.equal(slow[4].stages.ID, slow[3].stages.ID);
  assert.equal(fast[4].regs[5], 0);
  assert.equal(fast[5].regs[5], 7);
  assert.equal(fast[5].memory[32], 0);
  assert.equal(fast[6].memory[32], 14);
  assert.equal(fast.at(-1).regs[6], 14);
});

test('el salto genera el evento en EX y descarta las instrucciones de la ruta incorrecta', () => {
  for (const model of ['stall', 'forward']) {
    const frames = getTrace('control', model);
    assert.equal(frames[3].hazards[0].kind, 'control');
    assert.equal(frames[3].pc, 12);
    assert.equal(frames[4].stages.EX, null);
    assert.equal(frames[4].stages.ID, null);
    assert.ok(frames.every(frame => frame.regs[7] === 0));
    assert.equal(frames.at(-1).regs[8], 8);
    assert.equal(frames.at(-1).regs[9], 9);
  }
});
