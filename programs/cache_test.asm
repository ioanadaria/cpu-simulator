# Cache conflict test (hand-calculated).
# Expected: R1=7, R2=7, R3=9, R4=7; cache hits=1, misses=3.
        CACHE 1
        LW    R1, 0(R0)      # miss (cold)
        LW    R2, 0(R0)      # hit
        LW    R3, 32(R0)     # miss, evicts address 0 (same line)
        LW    R4, 0(R0)      # miss (conflict)
        HALT