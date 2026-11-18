.LCPI0_0:
        .quad   0x4004000000000000
main:
        addi    sp, sp, -144
        sw      ra, 140(sp)
        sw      s0, 136(sp)
        addi    s0, sp, 144
        li      a0, 0
        sw      a0, 132(sp)
        sw      a0, 68(sp)
        j       .LBB0_1
.LBB0_1:
        lw      a1, 68(sp)
        li      a0, 4
        blt     a0, a1, .LBB0_4
        j       .LBB0_2
.LBB0_2:
        lw      a0, 68(sp)
        fcvt.s.w        fa5, a0
        lui     a1, 261120
        fmv.w.x fa4, a1
        fmul.s  fa5, fa5, fa4
        slli    a1, a0, 2
        addi    a0, sp, 112
        add     a0, a0, a1
        fsw     fa5, 0(a0)
        lw      a0, 68(sp)
        fcvt.d.w        fa5, a0
        lui     a1, %hi(.LCPI0_0)
        fld     fa4, %lo(.LCPI0_0)(a1)
        fmul.d  fa5, fa5, fa4
        slli    a1, a0, 3
        addi    a0, sp, 72
        add     a0, a0, a1
        fsd     fa5, 0(a0)
        j       .LBB0_3
.LBB0_3:
        lw      a0, 68(sp)
        addi    a0, a0, 1
        sw      a0, 68(sp)
        j       .LBB0_1
.LBB0_4:
        li      a0, 0
        sw      a0, 64(sp)
        fcvt.d.w        fa5, zero
        fsd     fa5, 56(sp)
        sw      a0, 68(sp)
        j       .LBB0_5
.LBB0_5:
        lw      a1, 68(sp)
        li      a0, 4
        blt     a0, a1, .LBB0_7
        j       .LBB0_6
.LBB0_6:
        lw      a0, 68(sp)
        slli    a1, a0, 2
        addi    a0, sp, 112
        add     a0, a0, a1
        flw     fa4, 0(a0)
        flw     fa5, 64(sp)
        fadd.s  fa5, fa5, fa4
        fsw     fa5, 64(sp)
        lw      a0, 68(sp)
        slli    a1, a0, 3
        addi    a0, sp, 72
        add     a0, a0, a1
        fld     fa4, 0(a0)
        fld     fa5, 56(sp)
        fadd.d  fa5, fa5, fa4
        fsd     fa5, 56(sp)
        lw      a0, 68(sp)
        addi    a0, a0, 1
        sw      a0, 68(sp)
        j       .LBB0_5
.LBB0_7:
        li      a0, 0
        sw      a0, 20(sp)
        j       .LBB0_8
.LBB0_8:
        lw      a1, 20(sp)
        li      a0, 1
        blt     a0, a1, .LBB0_15
        j       .LBB0_9
.LBB0_9:
        li      a0, 0
        sw      a0, 16(sp)
        j       .LBB0_10
.LBB0_10:
        lw      a1, 16(sp)
        li      a0, 1
        blt     a0, a1, .LBB0_13
        j       .LBB0_11
.LBB0_11:
        fld     fa5, 56(sp)
        lw      a0, 20(sp)
        lw      a1, 16(sp)
        add     a2, a0, a1
        fcvt.d.w        fa4, a2
        fmul.d  fa5, fa5, fa4
        slli    a2, a0, 4
        addi    a0, sp, 24
        add     a0, a0, a2
        slli    a1, a1, 3
        add     a0, a0, a1
        fsd     fa5, 0(a0)
        j       .LBB0_12
.LBB0_12:
        lw      a0, 16(sp)
        addi    a0, a0, 1
        sw      a0, 16(sp)
        j       .LBB0_10
.LBB0_13:
        j       .LBB0_14
.LBB0_14:
        lw      a0, 20(sp)
        addi    a0, a0, 1
        sw      a0, 20(sp)
        j       .LBB0_8
.LBB0_15:
        flw     fa5, 64(sp)
        fcvt.d.s        fa5, fa5
        fld     fa4, 56(sp)
        fadd.d  fa5, fa5, fa4
        fld     fa4, 48(sp)
        fadd.d  fa5, fa5, fa4
        fsd     fa5, 8(sp)
        fld     fa5, 8(sp)
        fcvt.w.d        a0, fa5, rtz
        lw      ra, 140(sp)
        lw      s0, 136(sp)
        addi    sp, sp, 144
        ret
