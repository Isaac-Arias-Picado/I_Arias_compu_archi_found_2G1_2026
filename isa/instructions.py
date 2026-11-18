OP_LUI = 0b0110111
OP_AUIPC = 0b0010111
OP_JAL = 0b1101111
OP_JALR = 0b1100111
OP_BRANCH = 0b1100011
OP_LOAD = 0b0000011
OP_STORE = 0b0100011
OP_IMM = 0b0010011
OP_REG = 0b0110011
OP_FENCE = 0b0001111
OP_SYSTEM = 0b1110011

R_TYPE = {
    ("add", 0b000, 0b0000000),
    ("sub", 0b000, 0b0100000),
    ("sll", 0b001, 0b0000000),
    ("slt", 0b010, 0b0000000),
    ("sltu", 0b011, 0b0000000),
    ("xor", 0b100, 0b0000000),
    ("srl", 0b101, 0b0000000),
    ("sra", 0b101, 0b0100000),
    ("or", 0b110, 0b0000000),
    ("and", 0b111, 0b0000000),
    ("mul", 0b000, 0b0000001),
    ("mulh", 0b001, 0b0000001),
    ("mulhsu", 0b010, 0b0000001),
    ("mulhu", 0b011, 0b0000001),
    ("div", 0b100, 0b0000001),
    ("divu", 0b101, 0b0000001),
    ("rem", 0b110, 0b0000001),
    ("remu", 0b111, 0b0000001),
}

I_ALU = {
    ("addi", 0b000),
    ("slti", 0b010),
    ("sltiu", 0b011),
    ("xori", 0b100),
    ("ori", 0b110),
    ("andi", 0b111),
}

I_SHIFT = {
    ("slli", 0b001, 0b0000000),
    ("srli", 0b101, 0b0000000),
    ("srai", 0b101, 0b0100000),
}

LOADS = {
    ("lb", 0b000),
    ("lh", 0b001),
    ("lw", 0b010),
    ("lbu", 0b100),
    ("lhu", 0b101),
}

STORES = {
    ("sb", 0b000),
    ("sh", 0b001),
    ("sw", 0b010),
}

BRANCHES = {
    ("beq", 0b000),
    ("bne", 0b001),
    ("blt", 0b100),
    ("bge", 0b101),
    ("bltu", 0b110),
    ("bgeu", 0b111),
}

R_BY_KEY = {(f3, f7): n for n, f3, f7 in R_TYPE}
I_ALU_BY_F3 = {f3: n for n, f3 in I_ALU}
I_SHIFT_BY_KEY = {(f3, f7): n for n, f3, f7 in I_SHIFT}
LOAD_BY_F3 = {f3: n for n, f3 in LOADS}
STORE_BY_F3 = {f3: n for n, f3 in STORES}
BRANCH_BY_F3 = {f3: n for n, f3 in BRANCHES}
