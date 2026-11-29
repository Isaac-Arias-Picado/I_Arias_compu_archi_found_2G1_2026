from dataclasses import dataclass          # para los registros de segmentacion

from core.memory import MemoryAccessError, DEFAULT_SIZE
from cpu import stages as stage            # Operands, Result y las funciones de cada etapa
from cpu.base import ExecutionError, Processor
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

    def stages(self):
        return {
            "IF": format_instruction(decode(stage.fetch(self.memory, self.pc))) if self.pc < self.halt_address else None,
            "ID": format_instruction(decode(self.ifid.word)) if self.ifid else None,
            "EX": format_instruction(self.idex.instr) if self.idex else None,
            "MEM": format_instruction(self.exmem.instr) if self.exmem else None,
            "WB": format_instruction(self.memwb.instr) if self.memwb else None,
        }

    def step(self):
        if self.halted:
            return
        # salidas de este ciclo: lo que tendra cada registro el ciclo siguiente
        new_ifid = None
        new_idex = None
        new_exmem = None
        new_memwb = None
        jump = None
        stall = False
        rw_idex = None
        rw_exmem = None
        try:
            # WB: primero, para que ID lea los registros ya escritos
            if self.memwb:
                stage.write_back(self.memwb.instr, self.memwb.result, self.regs, self.fregs)
                self.instructions += 1
                if self.memwb.result.halt:
                            self.stop(exit_code=self.memwb.result.exit_code)
            # MEM
            if self.exmem:
                result_mem = stage.access_memory(self.exmem.instr, self.exmem.result, self.memory)
                new_memwb = MEMWB(self.exmem.instr, result_mem)
            # EX
            if self.idex:
                result_ex = stage.execute(self.idex.instr, self.idex.ops, self.idex.pc)
                if self.idex.pc+4 != result_ex.next_pc:
                    jump = result_ex.next_pc     
                if result_ex.halt:   
                    jump = self.halt_address
                new_exmem = EXMEM(self.idex.instr, result_ex)     
            # ID
            if self.ifid:
                if (jump is None):
                    instr, ops = stage.decode_operands(self.ifid.word, self.regs, self.fregs)
                    rr_id=self.register_read(instr)
                    if self.idex:
                        rw_idex=self.register_write(self.idex.instr,result_ex.dest)
                        if rw_idex is not None and rw_idex in rr_id:
                            stall = True
                        else:
                            stall = False
                            
                    if self.exmem:
                        rw_exmem=self.register_write(self.exmem.instr,self.exmem.result.dest)
                        if rw_exmem is not None and rw_exmem in rr_id:
                            stall = True
                        elif stall == False:
                            stall = False
                        else:
                            stall = True  
                    if stall == True:
                        new_ifid = self.ifid
                    else:
                        new_idex = IDEX(instr, ops, self.ifid.pc)
                    
            # IF
            if self.pc < self.halt_address and jump is None and stall == False:
                word = stage.fetch(self.memory, self.pc)
                new_ifid = IFID(word, self.pc)
        except (MemoryAccessError, DecodeError, ExecutionError) as error:
            self.stop(fault=str(error))
            return
        
        if new_ifid is not None and stall == False:
             self.pc += 4
        elif jump is not None:
            self.pc = jump
        self.cycle += 1
        self.time_ns += self.cycle_time_ns

        # el "flanco de reloj": todos los registros se actualizan juntos
        self.ifid = new_ifid
        self.idex = new_idex
        self.exmem = new_exmem
        self.memwb = new_memwb
        if not self.halted and self.pc >= self.halt_address and self.ifid is None and self.idex is None and self.exmem is None and self.memwb is None:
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

                       
                       
            
        
       
            
            
