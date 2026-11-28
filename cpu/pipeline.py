from dataclasses import dataclass          # para los registros de segmentacion

from core.memory import DEFAULT_SIZE       # tamano de memoria por defecto, para el __init__
from cpu import stages as stage            # Operands y Result (y despues las etapas)
from cpu.base import Processor             # la clase de la que hereda
from isa.disasm import format_instruction  # para escribir la instruccion en stages()
from isa.decoder import decode

#Registros no arquitectonicos para guardar los datos entre etapas

@dataclass(frozen=True)
class IFID:
    word: int            
    pc: int               


@dataclass(frozen=True)
class IDEX:
    instr: object          
    ops: stage.Operands    
    pc: int


@dataclass(frozen=True)
class EXMEM:
    instr: object
    result: stage.Result  

@dataclass(frozen=True)
class MEMWB:
    instr: object
    result: stage.Result  
    
class Pipeline(Processor):
    def __init__ (self, program, forwarding=False, memory_size=DEFAULT_SIZE):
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
        return {"FETCH":  format_instruction(decode(stage.fetch(self.memory, self.pc))) if self.pc < self.halt_address else None,
        "DECODE":  format_instruction(decode(self.ifid.word)) if self.ifid else None,
        "EXECUTE":  format_instruction(self.idex.instr) if self.idex else None,
        "MEMORY": format_instruction(self.exmem.instr) if self.exmem else None,
        "WRITE_BACK":  format_instruction(self.memwb.instr) if self.memwb else None,}
        
    
    def step(self):
        raise NotImplementedError