sum:
    MOV.Q R0, R2
    CLR.Q R0
    MAXS.Q R0, R1
    REP R1, (ADD.L [R2++], R0)
    RET
