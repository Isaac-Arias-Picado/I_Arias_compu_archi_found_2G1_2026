ALU_IMM = {
    "addi": "add",
    "slti": "slt",
    "sltiu": "sltu",
    "xori": "xor",
    "ori": "or",
    "andi": "and",
    "slli": "sll",
    "srli": "srl",
    "srai": "sra",
}

LOAD_INFO = {
    "lb": (1, True),
    "lh": (2, True),
    "lw": (4, False),
    "lbu": (1, False),
    "lhu": (2, False),
}

STORE_WIDTH = {"sb": 1, "sh": 2, "sw": 4}

SYSCALL_EXIT = (93, 10)
REG_A0 = 10
REG_A7 = 17
REG_RA = 1
REG_SP = 2
