main:
#Prueba con instrucciones con interdependencia pero con una instruccion de espacio en medio, para ver cuantos ciclos se pierden con stalls y con adelantamiento
addi a0, zero, 1
addi a1, zero, 2
addi a2, zero, 3
add a0, a1, a0
ret
