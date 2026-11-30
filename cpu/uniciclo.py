from core.memory import MemoryAccessError
from cpu import stages as stage
from cpu.base import ExecutionError, Processor
from cpu.control import modules_used
from cpu.latencias import UNICICLO_NS
from cpu.semantics import REG_A0
from isa.decoder import DecodeError
from isa.disasm import format_instruction


class Uniciclo(Processor):
    name = "uniciclo"
    cycle_time_ns = UNICICLO_NS

    def reset(self):
        super().reset()
        self.last = None

    def stages(self):
        return {"EJECUCION": format_instruction(self.last) if self.last else None}

    def step(self):
        if self.halted:
            return
        try:
            word = stage.fetch(self.memory, self.pc)
            instr, ops = stage.decode_operands(word, self.regs, self.fregs)
            result = stage.execute(instr, ops, self.pc)
            result = stage.access_memory(instr, result, self.memory)
            stage.write_back(instr, result, self.regs, self.fregs)
        except (MemoryAccessError, DecodeError, ExecutionError) as error:
            self.stop(fault=str(error))
            return
        self.pc = result.next_pc
        if result.halt:
            self.stop(exit_code=result.exit_code)
        self.last = instr
        self.active_modules = modules_used(instr)
        self.cycle += 1
        self.time_ns = self.cycle * self.cycle_time_ns
        self.instructions += 1
        if not self.halted and self.pc == self.halt_address:
            self.stop(exit_code=self.regs.read(REG_A0))