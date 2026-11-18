procesar_texto:
        addi    sp, sp, -32
        sw      ra, 28(sp)
        sw      s0, 24(sp)
        addi    s0, sp, 32
        sw      a0, 20(sp)
        sh      a1, 18(sp)
        sb      a2, 17(sp)
        li      a0, 0
        sw      a0, 12(sp)
        lw      a0, 20(sp)
        sw      a0, 8(sp)
        j       .LBB0_1
.LBB0_1:
        lw      a0, 8(sp)
        lbu     a0, 0(a0)
        beqz    a0, .LBB0_3
        j       .LBB0_2
.LBB0_2:
        lw      a1, 8(sp)
        lbu     a0, 0(a1)
        lbu     a2, 17(sp)
        add     a0, a0, a2
        sb      a0, 0(a1)
        lw      a0, 8(sp)
        lbu     a0, 0(a0)
        sh      a0, 6(sp)
        lh      a1, 6(sp)
        lw      a0, 12(sp)
        add     a0, a0, a1
        sw      a0, 12(sp)
        lw      a0, 8(sp)
        addi    a0, a0, 1
        sw      a0, 8(sp)
        j       .LBB0_1
.LBB0_3:
        lw      a0, 12(sp)
        lh      a1, 18(sp)
        add     a0, a0, a1
        lw      ra, 28(sp)
        lw      s0, 24(sp)
        addi    sp, sp, 32
        ret

main:
        addi    sp, sp, -32
        sw      ra, 28(sp)
        sw      s0, 24(sp)
        addi    s0, sp, 32
        li      a0, 0
        sw      a0, 0(sp)
        sw      a0, 20(sp)
        sb      a0, 16(sp)
        lui     a0, 399047
        addi    a0, a0, -184
        sw      a0, 12(sp)
        li      a0, 1000
        sh      a0, 10(sp)
        li      a0, 2
        sb      a0, 9(sp)
        lh      a1, 10(sp)
        lbu     a2, 9(sp)
        addi    a0, sp, 12
        call    procesar_texto
        mv      a1, a0
        lw      a0, 0(sp)
        sw      a1, 4(sp)
        lw      a2, 4(sp)
        lui     a1, %hi(g_resultado)
        sw      a2, %lo(g_resultado)(a1)
        lw      a1, %lo(g_resultado)(a1)
        lui     a2, %hi(g_short_final)
        sh      a1, %lo(g_short_final)(a2)
        lbu     a1, 12(sp)
        lui     a2, %hi(g_char_final)
        sb      a1, %lo(g_char_final)(a2)
        lw      ra, 28(sp)
        lw      s0, 24(sp)
        addi    sp, sp, 32
        ret

g_resultado:
        .word   0

g_short_final:
        .half   0

g_char_final:
        .byte   0
