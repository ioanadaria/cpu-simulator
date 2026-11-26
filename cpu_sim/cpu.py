def wrap32(x):
    """Wrap an integer into the signed 32-bit range."""
    x &= 0xFFFFFFFF
    return x - (1 << 32) if x >= 0x80000000 else x