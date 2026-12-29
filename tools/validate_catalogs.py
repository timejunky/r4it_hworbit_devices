"""Validate the shared gadget and material catalogs."""

from __future__ import annotations

import sys
from pathlib import Path

DEV = Path(r"F:\r4it\dev")


def _add_src(folder: str) -> None:
    src = DEV / folder / "src"
    text = str(src)
    if text not in sys.path:
        sys.path.insert(0, text)


def main() -> None:
    _add_src("r4it_laser_lib_gadgets")
    _add_src("r4it_laser_lib_materials")
    from laser_lib_gadgets import (
        load_all_gadgets,
        load_gadgets,
        load_module_profiles,
        load_printer_gadgets,
    )
    from laser_lib_materials import (
        load_all_materials,
        load_materials,
        load_printing_materials,
    )

    gadgets = load_gadgets()
    all_gadgets = load_all_gadgets()
    printers = load_printer_gadgets()
    materials = load_materials()
    all_materials = load_all_materials()
    print_materials = load_printing_materials()
    profiles = load_module_profiles()
    if len(gadgets) < 37:
        raise SystemExit(f"expected >= 37 laser gadgets, got {len(gadgets)}")
    if len(printers) < 15:
        raise SystemExit(f"expected >= 15 printer gadgets, got {len(printers)}")
    if len(materials) < 42:
        raise SystemExit(f"expected >= 42 laser materials, got {len(materials)}")
    if len(print_materials) < 15:
        raise SystemExit(f"expected >= 15 print materials, got {len(print_materials)}")
    if len(profiles) != 7:
        raise SystemExit(f"expected 7 module profiles, got {len(profiles)}")
    missing_physical = [row.get("name") for row in all_materials if not isinstance(row.get("physical"), dict)]
    if missing_physical:
        raise SystemExit(f"materials missing physical block: {missing_physical}")
    print(f"laser_gadgets={len(gadgets)} all_gadgets={len(all_gadgets)} printers={len(printers)}")
    print(f"laser_materials={len(materials)} all_materials={len(all_materials)} print_materials={len(print_materials)}")
    print(f"module_profiles={len(profiles)}")


if __name__ == "__main__":
    main()
