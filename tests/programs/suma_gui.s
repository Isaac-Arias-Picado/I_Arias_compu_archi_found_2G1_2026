# Suma 7 + 5, guarda el resultado en la direccion 0x40 y lo lee en a0.
.text
.globl main
main:
    addi t0, zero, 7
    addi t1, zero, 5
    add  t2, t0, t1
    sw   t2, 64(zero)
    lw   a0, 64(zero)
    ret
