mf_pipeline:
    PUSHP PAIR4
    PUSHP PAIR5
    SUB.Q 8, SP
    MOV.Q R3, R8
    MOV.Q R1, R9
    MOV.Q R0, R10
    MOV.Q R2, R1
    MOV.Q R8, R2
    MOV.Q R4, R3
    MOV.Q R5, R4
    MOV.Q R6, R5
    CALL mf_fir_three
    MOV.Q R0, R11
    MOV.Q R9, R0
    MOV.Q R10, R1
    MOV.Q R8, R2
    CALL mf_scale_store
    ADD.L R11, R0
    MOV.L R0, R2
    MOV.Q R9, R0
    MOV.Q R8, R1
    ADD.Q 8, SP
    POPP PAIR5
    POPP PAIR4
    JMP mf_bias_sum
