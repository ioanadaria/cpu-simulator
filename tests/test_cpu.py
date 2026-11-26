from cpu_sim.cpu import wrap32


def test_wrap32_leaves_small_values_alone():
    assert wrap32(5) == 5
    assert wrap32(-5) == -5


def test_wrap32_overflow_wraps_to_negative():
    assert wrap32(2**31) == -2**31
    assert wrap32(2147483647 + 1) == -2147483648


def test_wrap32_underflow_wraps_to_positive():
    assert wrap32(-2**31 - 1) == 2**31 - 1