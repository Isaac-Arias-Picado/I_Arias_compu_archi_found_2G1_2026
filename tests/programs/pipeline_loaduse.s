main:
#Programa para probar la carga de datos de memoria y manejo de control de riesgos con uns instruccion que lo usa justo despues
addi a0, zero, 1
addi sp, sp, -16
addi a2, zero, 0
sw a0, 0(sp)
lw a2, 0(sp)
add a0, a0, a2
addi sp, sp, 16
ret
