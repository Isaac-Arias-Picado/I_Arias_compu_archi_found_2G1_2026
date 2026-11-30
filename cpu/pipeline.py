from dataclasses import dataclass          # para los registros de segmentacion

from core.memory import MemoryAccessError, DEFAULT_SIZE
from cpu import stages as stage            # Operands, Result y las funciones de cada etapa
from cpu.base import ExecutionError, Processor
from cpu.control import modules_used
from isa.decoder import DecodeError, decode, Instruction
from isa.disasm import format_instruction  # para escribir la instruccion en stages()
from cpu.semantics import REG_A0, FP_STORE_WIDTH
from isa.instructions import FP_FORMS
# Registros no arquitectonicos para guardar los datos entre etapas

@dataclass(frozen=True)
class IFID:
    word: int
    pc: int


@dataclass(frozen=True)
class IDEX:
    instr: Instruction
    ops: stage.Operands
    pc: int


@dataclass(frozen=True)
class EXMEM:
    instr: Instruction
    result: stage.Result


@dataclass(frozen=True)
class MEMWB:
    instr: Instruction
    result: stage.Result


class Pipeline(Processor):
    name = "pipeline"

    def __init__(self, program, forwarding=False, memory_size=DEFAULT_SIZE):
        self.forwarding = forwarding
        super().__init__(program, memory_size)
        self.name = "segmentado con adelantamiento" if forwarding else "segmentado con stalls"

    def reset(self):
        super().reset()
        self.ifid = None
        self.idex = None
        self.exmem = None
        self.memwb = None

        self._cycle_stages = dict.fromkeys(("IF", "ID", "EX", "MEM", "WB"))

    def stages(self):
        # Describe la actividad del último ciclo, sin volver a leer la memoria.
        visible = {}
        for name, item in self._cycle_stages.items():
            if isinstance(item, int):
                try:
                    item = decode(item)
                except DecodeError:
                    # Una palabra especulativa puede descartarse antes de llegar a ID.
                    visible[name] = f"0x{item:08X}"
                    continue
            visible[name] = format_instruction(item) if item is not None else None
        return visible

    def step(self):
        if self.halted:
            return
        self.active_modules = set()
        self.hazards = []
        occupied = self._cycle_stages = {
            "IF": None,
            "ID": self.ifid.word if self.ifid else None,
            "EX": self.idex.instr if self.idex else None,
            "MEM": self.exmem.instr if self.exmem else None,
            "WB": self.memwb.instr if self.memwb else None,
        }
        new_ifid = new_idex = new_exmem = new_memwb = None
        jump = None
        stall = False
        try:
            if self.memwb:
                stage.write_back(self.memwb.instr, self.memwb.result, self.regs, self.fregs)
                dest = self.memwb.result.dest
                if dest:
                    self.active_modules.update(("writeback", "regfile" if dest == "x" else "fregfile"))
                self.instructions += 1
                if self.memwb.result.halt:
                    self.stop(exit_code=self.memwb.result.exit_code)

            if self.exmem:
                result_mem = stage.access_memory(self.exmem.instr, self.exmem.result, self.memory)
                if self.exmem.result.address is not None:
                    self.active_modules.add("dmem")
                new_memwb = MEMWB(self.exmem.instr, result_mem)

            if self.idex:
                instr = self.idex.instr
                result_ex = stage.execute(instr, self.idex.ops, self.idex.pc)
                self.active_modules.update(modules_used(instr) & {"alu", "fpu", "branch"})
                if result_ex.halt:
                    jump = self.halt_address
                elif result_ex.next_pc != self.idex.pc + 4:
                    jump = result_ex.next_pc
                if jump is not None:
                    self.active_modules.update(("control", "pc", "hazard"))
                    self.hazards.append({"kind": "control", "label":
                        f"{format_instruction(instr)}: se redirige el PC a 0x{jump:08X} y se vacían IF e ID."})
                new_exmem = EXMEM(instr, result_ex)

            if self.ifid and jump is None:
                instr, ops = stage.decode_operands(self.ifid.word, self.regs, self.fregs)
                self.active_modules.update(modules_used(instr) & {"control", "regfile", "fregfile", "immgen"})
                sources = self.register_read(instr)
                for producer in (new_exmem, self.exmem):
                    if producer is None:
                        continue
                    register = self.register_write(producer.instr, producer.result.dest)
                    if register in sources:
                        bank, index = register
                        self.hazards.append({"kind": "data", "label":
                            f"{format_instruction(instr)} espera en ID por {bank}{index}; burbuja hacia EX."})
                        self.active_modules.add("hazard")
                        stall = True
                        break
                if stall:
                    new_ifid = self.ifid
                else:
                    new_idex = IDEX(instr, ops, self.ifid.pc)

            if self.pc < self.halt_address and jump is None and not stall:
                word = stage.fetch(self.memory, self.pc)
                occupied["IF"] = word
                self.active_modules.update(("pc", "imem"))
                new_ifid = IFID(word, self.pc)
                self.pc += 4
            elif jump is not None:
                self.pc = jump
        except (MemoryAccessError, DecodeError, ExecutionError) as error:
            self.stop(fault=str(error))
            return

        self.cycle += 1
        self.time_ns += self.cycle_time_ns
        self.ifid, self.idex, self.exmem, self.memwb = new_ifid, new_idex, new_exmem, new_memwb
        if self.pc >= self.halt_address and not any((self.ifid, self.idex, self.exmem, self.memwb)) and not self.halted:
            self.stop(exit_code=self.regs.read(REG_A0))

    def register_read(self, instr):
        lst = []
        if(instr.name in FP_FORMS):
            form = FP_FORMS[instr.name]
            if(form.src1 is not None):
                tpl = (form.src1,instr.rs1)
                lst.append(tpl)
            if(form.src2 is not None):
                tpl = (form.src2,instr.rs2)
                lst.append(tpl)
            if(form.src3 is not None):
                tpl = (form.src3,instr.rs3)
                lst.append(tpl)
        elif(instr.name in ("ecall","ebreak")):
            lst.append(("x",10))
            lst.append(("x",17))
        elif(instr.name in FP_STORE_WIDTH):
            lst.append(("x",instr.rs1))
            lst.append(("f",instr.rs2))
        else:
            lst.append(("x",instr.rs1))
            lst.append(("x",instr.rs2))
        return lst
    
    def register_write(self,instr,dest):
        if(dest == "x"):
            return None if instr.rd == 0 else ("x",instr.rd)
        elif(dest in ("fs","fd")):
            return ("f",instr.rd)
        else:
            return None
