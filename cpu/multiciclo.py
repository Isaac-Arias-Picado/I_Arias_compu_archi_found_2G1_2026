from core.memory import MemoryAccessError
from cpu import stages as stage
from cpu.base import ExecutionError, Processor
from cpu.control import modules_used
from cpu.latencias import MULTICICLO_NS
from cpu.semantics import FP_LOAD_INFO, FP_STORE_WIDTH, LOAD_INFO, REG_A0, STORE_WIDTH
from isa.decoder import DecodeError, decode
from isa.disasm import format_instruction

LOADS = {*LOAD_INFO, *FP_LOAD_INFO}
MEMORY_OPS = LOADS | {*STORE_WIDTH, *FP_STORE_WIDTH}

# Modulos que puede usar cada etapa
STAGE_MODULES = {
    "IF": {"pc", "imem", "ir"},
    "ID": {"control", "regfile", "fregfile", "immgen"},
    "EX": {"alu", "fpu", "branch", "aluout"},
    "MEM": {"dmem", "mdr"},
    "WB": {"writeback", "regfile", "fregfile"},
}


class Multiciclo(Processor):
    """Ejecuta una instruccion a la vez, una etapa por ciclo."""
    name = "multiciclo"
    cycle_time_ns = MULTICICLO_NS

    def reset(self):
        super().reset()
        self.next_stage = "IF"
        self.current_stage = None
        # registros intermedios entre etapas
        self.word = None
        self.instr = None
        self.ops = None
        self.result = None

    def stages(self):
        text = format_instruction(self.instr) if self.instr else None
        return {name: text if name == self.current_stage else None for name in STAGE_MODULES}

    def step(self):
        if self.halted:
            return
        current = self.next_stage
        try:
            following = self._run_stage(current)
        except (MemoryAccessError, DecodeError, ExecutionError) as error:
            self.stop(fault=str(error))
            return
        self.current_stage = current
        self.active_modules = self._modules(current)
        self.cycle += 1
        self.time_ns = self.cycle * self.cycle_time_ns
        if following:
            self.next_stage = following
        else:
            self._finish_instruction()

    def _run_stage(self, current):
        """Ejecuta una etapa y devuelve la siguiente (None si la instruccion termino)."""
        if current == "IF":
            self.word = stage.fetch(self.memory, self.pc)
            self.instr = decode(self.word)  # para mostrarla desde IF
            return "ID"
        if current == "ID":
            self.instr, self.ops = stage.decode_operands(self.word, self.regs, self.fregs)
            return "EX"
        if current == "EX":
            self.result = stage.execute(self.instr, self.ops, self.pc)
            if self.instr.fmt == 'A' or self.instr.name in MEMORY_OPS:
                return "MEM"
        elif current == "MEM":
            self.result = stage.access_memory(self.instr, self.result, self.memory)
        else:
            stage.write_back(self.instr, self.result, self.regs, self.fregs)
            return None
        # despues de EX o MEM solo se pasa a WB si hay registro destino
        return "WB" if self.result.dest else None

    def _modules(self, current):
        used = modules_used(self.instr) | {"ir"}
        if "alu" in used and self.instr.fmt != "B":
            used.add("aluout")
        if self.instr.fmt == 'A' or self.instr.name in LOADS:
            used.add("mdr")
        return used & STAGE_MODULES[current]

    def _finish_instruction(self):
        self.next_stage = "IF"
        self.instructions += 1
        self.pc = self.result.next_pc
        if self.result.halt:
            self.stop(exit_code=self.result.exit_code)
        elif self.pc == self.halt_address:
            self.stop(exit_code=self.regs.read(REG_A0))