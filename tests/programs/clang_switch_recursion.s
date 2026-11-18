factorial:
        addi    sp, sp, -32
        sw      ra, 28(sp)
        sw      s0, 24(sp)
        addi    s0, sp, 32
        sw      a0, 16(sp)
        lw      a1, 16(sp)
        li      a0, 1
        blt     a0, a1, .LBB0_2
        j       .LBB0_1
.LBB0_1:
        li      a0, 1
        sw      a0, 20(sp)
        j       .LBB0_3
.LBB0_2:
        lw      a0, 16(sp)
        sw      a0, 12(sp)
        addi    a0, a0, -1
        call    factorial
        mv      a1, a0
        lw      a0, 12(sp)
        mul     a0, a0, a1
        sw      a0, 20(sp)
        j       .LBB0_3
.LBB0_3:
        lw      a0, 20(sp)
        lw      ra, 28(sp)
        lw      s0, 24(sp)
        addi    sp, sp, 32
        ret

procesar_switch:
        addi    sp, sp, -32
        sw      ra, 28(sp)
        sw      s0, 24(sp)
        addi    s0, sp, 32
        sw      a0, 16(sp)
        lw      a1, 16(sp)
        sw      a1, 12(sp)
        li      a0, 4
        bltu    a0, a1, .LBB1_7
        lw      a0, 12(sp)
        slli    a1, a0, 2
        lui     a0, %hi(.LJTI1_0)
        addi    a0, a0, %lo(.LJTI1_0)
        add     a0, a0, a1
        lw      a0, 0(a0)
        jr      a0
.LBB1_2:
        li      a0, 100
        sw      a0, 20(sp)
        j       .LBB1_8
.LBB1_3:
        li      a0, 200
        sw      a0, 20(sp)
        j       .LBB1_8
.LBB1_4:
        li      a0, 300
        sw      a0, 20(sp)
        j       .LBB1_8
.LBB1_5:
        li      a0, 400
        sw      a0, 20(sp)
        j       .LBB1_8
.LBB1_6:
        li      a0, 500
        sw      a0, 20(sp)
        j       .LBB1_8
.LBB1_7:
        li      a0, -1
        sw      a0, 20(sp)
        j       .LBB1_8
.LBB1_8:
        lw      a0, 20(sp)
        lw      ra, 28(sp)
        lw      s0, 24(sp)
        addi    sp, sp, 32
        ret
.LJTI1_0:
        .word   .LBB1_2
        .word   .LBB1_3
        .word   .LBB1_4
        .word   .LBB1_5
        .word   .LBB1_6

main:
        addi    sp, sp, -32
        sw      ra, 28(sp)
        sw      s0, 24(sp)
        addi    s0, sp, 32
        li      a0, 0
        sw      a0, 20(sp)
        sw      a0, 12(sp)
        sw      a0, 16(sp)
        j       .LBB2_1
.LBB2_1:
        lw      a1, 16(sp)
        li      a0, 4
        blt     a0, a1, .LBB2_4
        j       .LBB2_2
.LBB2_2:
        lw      a0, 16(sp)
        slli    a1, a0, 2
        lui     a0, %hi(arreglo_global)
        addi    a0, a0, %lo(arreglo_global)
        add     a0, a0, a1
        lw      a1, 0(a0)
        lw      a0, 12(sp)
        add     a0, a0, a1
        sw      a0, 12(sp)
        j       .LBB2_3
.LBB2_3:
        lw      a0, 16(sp)
        addi    a0, a0, 1
        sw      a0, 16(sp)
        j       .LBB2_1
.LBB2_4:
        lw      a0, 12(sp)
        lui     a1, %hi(mensaje_global)
        lbu     a1, %lo(mensaje_global)(a1)
        add     a0, a0, a1
        lui     a1, %hi(g_resultado_arreglo)
        sw      a0, %lo(g_resultado_arreglo)(a1)
        li      a0, 3
        call    procesar_switch
        lui     a1, %hi(g_resultado_switch)
        sw      a0, %lo(g_resultado_switch)(a1)
        li      a0, 5
        call    factorial
        lui     a1, %hi(g_resultado_recursion)
        sw      a0, %lo(g_resultado_recursion)(a1)
        li      a0, 0
        lw      ra, 28(sp)
        lw      s0, 24(sp)
        addi    sp, sp, 32
        ret

arreglo_global:
        .word   10
        .word   20
        .word   30
        .word   40
        .word   50

mensaje_global:
        .asciz  "RISC-V"

g_resultado_arreglo:
        .word   0

g_resultado_switch:
        .word   0

g_resultado_recursion:
        .word   0
