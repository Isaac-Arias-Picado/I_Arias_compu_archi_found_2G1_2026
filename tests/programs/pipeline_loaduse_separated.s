main: 
#Programa para verificar que se use adelantemiento sin crear burbuja
addi sp, sp, -16
addi a0, zero, 1
addi a1, zero, 0
sw a0, 0(sp)
lw a1, 0(sp)
addi a2, zero, 1
add a0, a1, a0
addi sp, sp, 16
ret