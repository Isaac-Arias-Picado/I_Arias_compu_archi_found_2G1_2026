main:
#Prueba con instrucciones con interdependencia entre ellas, para verificar que el stall o el adelantamiento resuelvan el riesgo de datos
addi a0, zero, 1
addi a1, zero, 2
add a0, a1, a0
ret
