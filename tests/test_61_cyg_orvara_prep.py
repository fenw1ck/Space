import importlib.util
from pathlib import Path

module_path = Path(__file__).resolve().parents[1] / "tools" / "prepare_61cyg_orvara_inputs.py"
spec = importlib.util.spec_from_file_location("prepare_61cyg_orvara_inputs", module_path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

convert_position_angle_to_companion_relative_primary = module.convert_position_angle_to_companion_relative_primary


def test_relative_position_angle_reverses_component_order():
    assert convert_position_angle_to_companion_relative_primary(0.0) == 180.0
    assert convert_position_angle_to_companion_relative_primary(152.5) == 332.5
    assert convert_position_angle_to_companion_relative_primary(270.0) == 90.0
