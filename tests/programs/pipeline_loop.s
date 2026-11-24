main:
#Programa para probar funcionamiento de bucles
addi t0, zero, 3
addi a0, zero, 0        
loop:
addi a0, a0, 2          
addi t0, t0, -1         
bne  t0, zero, loop
ret