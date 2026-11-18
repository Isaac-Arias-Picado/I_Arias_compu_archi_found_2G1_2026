from core.alu import alu, branch_taken
from core.memory import MemoryAccessError
from cpu.base import ExecutionError, Processor
from cpu.control import modules_used
from cpu.semantics import (
    ALU_IMM, FP_LOAD_INFO, FP_STORE_WIDTH, LOAD_INFO, REG_A0, REG_A7, STORE_WIDTH,
    SYSCALL_EXIT, execute_fp, fp_load, fp_store_value,
)
from isa.decoder import DecodeError, decode, sign_extend
from isa.disasm import format_instruction

MASK32 = 0xFFFFFFFF


class Uniciclo(Processor):
    name = "uniciclo"

    def reset(self):
        super().reset()
        self.last = None

    def stages(self):
        return {"EJECUCION": format_instruction(self.last) if self.last else None}

    def step(self):
        if self.halted:
            return
        try:
            instr = decode(self.memory.read(self.pc, 4))
            self._execute(instr)
        except (MemoryAccessError, DecodeError, ExecutionError) as error:
            self.stop(fault=str(error))
            return
        self.last = instr
        self.active_modules = modules_used(instr)
        self.cycle += 1
        self.time_ns += self.cycle_time_ns
        self.instructions += 1
        if not self.halted and self.pc == self.halt_address:
            self.stop(exit_code=self.regs.read(REG_A0))

    def _execute(self, i):
        regs, mem, pc, name = self.regs, self.memory, self.pc, i.name
        a, b = regs.read(i.rs1), regs.read(i.rs2)
        next_pc = pc + 4
        if i.fmt == "R":
            regs.write(i.rd, alu(name, a, b))
        elif name in ALU_IMM:
            regs.write(i.rd, alu(ALU_IMM[name], a, i.imm))
        elif name in LOAD_INFO:
            width, signed = LOAD_INFO[name]
            value = mem.read((a + i.imm) & MASK32, width)
            regs.write(i.rd, sign_extend(value, 8 * width) if signed else value)
        elif name in STORE_WIDTH:
            mem.write((a + i.imm) & MASK32, STORE_WIDTH[name], b)
        elif name in FP_LOAD_INFO:
            fp_load(i, self.fregs, mem.read((a + i.imm) & MASK32, FP_LOAD_INFO[name]))
        elif name in FP_STORE_WIDTH:
            mem.write((a + i.imm) & MASK32, FP_STORE_WIDTH[name], fp_store_value(i, self.fregs))
        elif i.fmt in ("F", "F4"):
            execute_fp(i, regs, self.fregs)
        elif i.fmt == "B":
            if branch_taken(name, a, b):
                next_pc = pc + i.imm
        elif name == "lui":
            regs.write(i.rd, i.imm)
        elif name == "auipc":
            regs.write(i.rd, pc + i.imm)
        elif name == "jal":
            regs.write(i.rd, pc + 4)
            next_pc = pc + i.imm
        elif name == "jalr":
            regs.write(i.rd, pc + 4)
            next_pc = (a + i.imm) & ~1
        elif name == "ecall":
            if regs.read(REG_A7) not in SYSCALL_EXIT:
                raise ExecutionError(f"ecall no soportada: {regs.read(REG_A7)}")
            self.stop(exit_code=regs.read(REG_A0))
        elif name == "ebreak":
            self.stop(exit_code=regs.read(REG_A0))
        self.pc = next_pc & MASK32
