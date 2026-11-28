main:
#Prueba con instrucciones con interdependencia y actualizacion de a0, para ver si se toma el valor mas nuevo o el viejo
addi a0, zero, 1
addi a0, zero, 2
add a0, a0, a0
ret
