# Sums 1..N, where N is read from memory address 0.
# Result is stored at memory address 4.
        CACHE 1             # turn cache on
        LW    R1, 0(R0)     # R1 = N, used as the counter
        ADDI  R2, R0, 0     # R2 = running sum
loop:   ADD   R2, R2, R1    # sum += counter
        ADDI  R1, R1, -1    # counter -= 1
        BNE   R1, R0, loop  # repeat while counter != 0
        SW    R2, 4(R0)     # store the result
        HALT