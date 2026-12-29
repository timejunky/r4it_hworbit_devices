from laser_lib_gadgets import (
    SCHEMA,
    catalog_path,
    filter_gadgets,
    filter_modules,
    load_all_gadgets,
    load_catalog,
    load_gadgets,
    load_laser_gadgets,
    load_module_profiles,
    load_printer_gadgets,
    module_capability,
    resolve_build_volume_mm,
)


def test_gadgets_catalog_contains_snapmaker() -> None:
    gadgets = {row["identifier"]: row for row in load_gadgets()}
    device = gadgets["snapmaker_a350t"]
    names = [module["name"] for module in device["modules"]]
    assert "40 W Diode" in names
    assert device["bed_width_mm"] == 320.0
    assert device["is_combi"] is True
    assert set(device["main_modes"]) == {"laser", "fdm", "cnc"}
    assert resolve_build_volume_mm(device) == (320.0, 350.0, 330.0)
    diode40 = next(m for m in device["modules"] if m["name"] == "40 W Diode")
    assert diode40["specification"]["mode_gcode"]["half_diode"] == "M2000 L23 P0"
    assert diode40["specification"]["mode_gcode"]["full_diode"] == "M2000 L23 P1"


def test_gadgets_catalog_is_the_shared_source() -> None:
    assert load_catalog()["schema"] == SCHEMA == "r4it.laser_lib_gadgets.v2"
    laser_gadgets = load_gadgets()
    assert len(laser_gadgets) == len(load_laser_gadgets()) >= 37
    all_gadgets = load_all_gadgets()
    identifiers = [row["identifier"] for row in all_gadgets]
    assert catalog_path().name == "gadgets.json"
    assert len(set(identifiers)) == len(all_gadgets)
    for row in laser_gadgets:
        assert row["identifier"]
        assert row["name"]
        assert row["modules"]
        module_ids = [module["module_id"] for module in row["modules"]]
        assert all(module_ids)
        assert len(set(module_ids)) == len(module_ids)
        for mod in row["modules"]:
            assert mod["main_mode"] == "laser"
            assert mod["sub_mode"]
            assert isinstance(mod["specification"], dict)


def test_v2_modern_options_combi_and_granulate_powder_printers() -> None:
    by_id = {row["identifier"]: row for row in load_all_gadgets()}
    x1 = by_id["xtool_x1"]
    assert x1["options"]["air_assist"] == "auto"
    assert x1["options"]["rotary_axis"] is True
    assert x1["options"]["conveyor_feeder"] is True
    assert x1["options"]["curved_surface_3d"] is True

    h2d = by_id["bambu_h2d"]
    assert h2d["is_combi"] is True
    assert set(h2d["main_modes"]) == {"fdm", "laser"}
    assert h2d["options"]["active_chamber_preheat"]["max_temp_c"] == 65
    assert h2d["options"]["multi_material_system"]["active_drying"] is True
    assert len(filter_modules(h2d, main_mode="fdm")) == 1
    assert len(filter_modules(h2d, main_mode="laser")) == 1

    # Granulate, polymer powder (SLS), and metal powder (LPBF/MIM) printers
    assert any(g["identifier"] == "piocreat_g5_pro" for g in load_printer_gadgets(feedstock_form="granulate"))
    assert any(g["identifier"] == "formlabs_fuse_1_plus" for g in load_printer_gadgets(main_modes=("sls",), feedstock_form="powder"))
    assert any(g["identifier"] == "eos_m290" for g in load_printer_gadgets(main_modes=("metal",), feedstock_form="metal_powder"))
    assert any(g["identifier"] == "aim3d_exam_255" for g in load_printer_gadgets(main_modes=("metal",), feedstock_form="metal_pellet"))

    # Default load_gadgets() excludes 3D-only printers
    laser_ids = {row["identifier"] for row in load_gadgets()}
    assert "bambu_p1s" not in laser_ids
    assert "piocreat_g5_pro" not in laser_ids
    assert "eos_m290" not in laser_ids
    assert "xtool_x1" in laser_ids
    assert "bambu_h2d" in laser_ids

    preheat = filter_gadgets(main_mode="fdm", required_options=("active_chamber_preheat",))
    assert {"bambu_h2d", "creality_k2_plus", "prusa_core_one", "qidi_plus4"} <= {r["identifier"] for r in preheat}


def test_module_profiles_are_the_shared_laser_physics() -> None:
    profiles = {row["profile_id"]: row for row in load_module_profiles()}
    assert set(profiles) == {
        "diode_450",
        "ir_1064",
        "co2_10600",
        "fiber_1064",
        "mopa_1064",
        "uv_355",
        "green_532",
    }
    assert profiles["uv_355"]["spot_size_mm"] == 0.015
    assert "q_pulse" in profiles["mopa_1064"]["parameters"]
    spot, haz, parameters = module_capability("Diode", 450.0)
    assert spot == 0.08
    assert haz == 1.0
    assert parameters == ("power", "speed", "interval")
