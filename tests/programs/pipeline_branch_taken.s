main:
#Programa para verificar que se de un vaciado del pipeline tras fallar prediccion de salto con beq
addi a0, zero, 1
addi a1, zero, 1
addi a2, zero, 2
beq a0, a1, salto
add a0, a1, a0
sub a0, a2, a0
ret

salto:
ret
