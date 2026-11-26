from cpu_sim.errors import AssemblyError, SimulatorError


def test_assembly_error_includes_line_number():
    err = AssemblyError("unknown instruction 'ADDD'", line_no=7)
    assert str(err) == "Error (line 7): unknown instruction 'ADDD'"


def test_all_errors_share_a_base_class():
    assert issubclass(AssemblyError, SimulatorError)