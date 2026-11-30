"""Latencias de los elementos de hardware y tiempo de ciclo de cada procesador.

Los retardos de los elementos vienen de UC Berkeley CS 61C (verano 2023),
Discussion 8 "RISC-V Pipelining and Hazards", seccion "Performance Analysis".
El tiempo de ciclo sale de la formula que usa ese mismo material:

    t_ciclo >= t_clk-a-q + t_camino_combinacional_mas_largo + t_setup

Todo se expresa en picosegundos (ps) y se convierte a ns al final. Los valores
son de referencia academica, no de una tecnologia concreta.
"""

# --- retardos de los elementos (ps) ---
CLK_A_Q = 30      # registro: el dato sale despues del flanco
SETUP = 20        # registro: el dato debe estar listo antes del flanco
MUX = 25          # multiplexor de 2 entradas
ALU = 200
MEMORIA = 250     # lectura de memoria de instrucciones o de datos
BANCO = 100       # lectura del banco de registros

# --- retardo de cada etapa: registro de salida + logica + setup (ps) ---
IF = CLK_A_Q + MEMORIA + SETUP
ID = CLK_A_Q + BANCO + SETUP
EX = CLK_A_Q + MUX + ALU + SETUP            # el mux es el de ALUSrc
MEM = CLK_A_Q + MEMORIA + SETUP
WB = CLK_A_Q + MUX + SETUP                  # el mux es el de WBSel

# con adelantamiento, antes de la ALU hay un mux de 3 entradas
# (dos niveles de mux de 2 entradas): registro, resultado de MEM o de WB
EX_ADELANTAMIENTO = EX + 2 * MUX


def a_ns(picosegundos):
    return picosegundos / 1000


# uniciclo: una instruccion completa en un ciclo, el camino mas largo es lw
UNICICLO_NS = a_ns(CLK_A_Q + MEMORIA + BANCO + MUX + ALU + MEMORIA + MUX + SETUP)

# multiciclo y segmentado: el ciclo lo marca la etapa mas lenta
MULTICICLO_NS = a_ns(max(IF, ID, EX, MEM, WB))
SEGMENTADO_STALLS_NS = a_ns(max(IF, ID, EX, MEM, WB))
SEGMENTADO_ADELANTAMIENTO_NS = a_ns(max(IF, ID, EX_ADELANTAMIENTO, MEM, WB))
