from tools.prepare_61cyg_orvara_inputs import convert_position_angle_to_companion_relative_primary


def test_relative_position_angle_reverses_component_order():
    assert convert_position_angle_to_companion_relative_primary(0.0) == 180.0
    assert convert_position_angle_to_companion_relative_primary(152.5) == 332.5
    assert convert_position_angle_to_companion_relative_primary(270.0) == 90.0
