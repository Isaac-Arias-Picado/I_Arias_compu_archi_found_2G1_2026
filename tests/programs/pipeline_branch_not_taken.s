main:
#Programa para verificar que no se pierdan ciclos cuando el beq no salta, porque la prediccion de no tomado acierta
addi a0, zero, 2
addi a1, zero, 1
addi a2, zero, 2
beq a0, a1, salto
add a0, a1, a0
sub a0, a0, a2
ret

salto:
ret
