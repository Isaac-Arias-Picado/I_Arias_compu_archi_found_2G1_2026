main: 
#Se verifica el forwarding en la etapa de MEM antes de escribir el dato en WB
addi sp, sp, -4
addi a0, zero, 1
sw a0, 0(sp)
lw a0, 0(sp)
addi sp, sp, 4
ret