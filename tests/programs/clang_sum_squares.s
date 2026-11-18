main:
        addi    sp, sp, -112
        sw      ra, 108(sp)
        sw      s0, 104(sp)
        addi    s0, sp, 112
        li      a0, 0
        sw      a0, 100(sp)
        sw      a0, 56(sp)
        j       .LBB0_1
.LBB0_1:
        lw      a1, 56(sp)
        li      a0, 9
        blt     a0, a1, .LBB0_4
        j       .LBB0_2
.LBB0_2:
        lw      a1, 56(sp)
        mul     a0, a1, a1
        slli    a2, a1, 2
        addi    a1, sp, 60
        add     a1, a1, a2
        sw      a0, 0(a1)
        j       .LBB0_3
.LBB0_3:
        lw      a0, 56(sp)
        addi    a0, a0, 1
        sw      a0, 56(sp)
        j       .LBB0_1
.LBB0_4:
        li      a0, 0
        sw      a0, 52(sp)
        sw      a0, 56(sp)
        j       .LBB0_5
.LBB0_5:
        lw      a1, 56(sp)
        li      a0, 9
        blt     a0, a1, .LBB0_7
        j       .LBB0_6
.LBB0_6:
        lw      a0, 56(sp)
        slli    a1, a0, 2
        addi    a0, sp, 60
        add     a0, a0, a1
        lw      a1, 0(a0)
        lw      a0, 52(sp)
        add     a0, a0, a1
        sw      a0, 52(sp)
        lw      a0, 56(sp)
        addi    a0, a0, 1
        sw      a0, 56(sp)
        j       .LBB0_5
.LBB0_7:
        li      a0, 0
        sw      a0, 12(sp)
        j       .LBB0_8
.LBB0_8:
        lw      a1, 12(sp)
        li      a0, 2
        blt     a0, a1, .LBB0_15
        j       .LBB0_9
.LBB0_9:
        li      a0, 0
        sw      a0, 8(sp)
        j       .LBB0_10
.LBB0_10:
        lw      a1, 8(sp)
        li      a0, 2
        blt     a0, a1, .LBB0_13
        j       .LBB0_11
.LBB0_11:
        lw      a1, 12(sp)
        addi    a0, a1, 1
        lw      a2, 8(sp)
        addi    a3, a2, 1
        mul     a0, a0, a3
        slli    a3, a1, 2
        slli    a1, a1, 3
        add     a3, a3, a1
        addi    a1, sp, 16
        add     a1, a1, a3
        slli    a2, a2, 2
        add     a1, a1, a2
        sw      a0, 0(a1)
        j       .LBB0_12
.LBB0_12:
        lw      a0, 8(sp)
        addi    a0, a0, 1
        sw      a0, 8(sp)
        j       .LBB0_10
.LBB0_13:
        j       .LBB0_14
.LBB0_14:
        lw      a0, 12(sp)
        addi    a0, a0, 1
        sw      a0, 12(sp)
        j       .LBB0_8
.LBB0_15:
        lw      a0, 52(sp)
        lw      a1, 48(sp)
        add     a0, a0, a1
        lw      ra, 108(sp)
        lw      s0, 104(sp)
        addi    sp, sp, 112
        ret
