from core.fregisters import FloatRegisterFile
from core.memory import DEFAULT_SIZE, Memory
from core.registers import RegisterFile
from cpu.semantics import REG_RA, REG_SP

DEFAULT_MAX_CYCLES = 1_000_000


class ExecutionError(Exception):
    pass


class Processor:
    name = "base"
    cycle_time_ns = 1.0

    def __init__(self, program, memory_size=DEFAULT_SIZE):
        self.program = program
        self.memory_size = memory_size
        self.reset()

    def reset(self):
        self.memory = Memory(self.memory_size)
        self.program.load_into(self.memory)
        self.regs = RegisterFile()
        self.fregs = FloatRegisterFile()
        self.regs.write(REG_SP, self.memory_size)
        self.regs.write(REG_RA, self.memory_size)
        self.pc = self.program.entry
        self.cycle = 0
        self.time_ns = 0.0
        self.instructions = 0
        self.halted = False
        self.exit_code = None
        self.fault = None
        self.active_modules = set()
        self.hazards = []

    @property
    def halt_address(self):
        return self.memory_size

    def step(self):
        raise NotImplementedError

    def stages(self):
        raise NotImplementedError

    def run(self, max_cycles=DEFAULT_MAX_CYCLES):
        while not self.halted and self.cycle < max_cycles:
            self.step()
        if not self.halted:
            self.halted = True
            self.fault = "limite de ciclos excedido"

    def stop(self, exit_code=None, fault=None):
        self.halted = True
        self.exit_code = exit_code
        self.fault = fault

    def snapshot(self):
        return {
            "processor": self.name,
            "cycle": self.cycle,
            "time_ns": self.time_ns,
            "pc": self.pc,
            "regs": self.regs.dump(),
            "fregs": self.fregs.dump(),
            "memory": self.memory.dump(),
            "stages": self.stages(),
            "active_modules": sorted(self.active_modules),
            "hazards": list(self.hazards),
            "instructions": self.instructions,
            "halted": self.halted,
            "exit_code": self.exit_code,
            "fault": self.fault,
        }
