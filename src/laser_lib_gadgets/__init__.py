"""Shared multi-mode device & module catalog for LaserMorph, TypeForge, LazyLaserBrain, and Unpaved 3D."""

from .loader import (
    PRINTER_MAIN_MODES,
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
    resolve_build_volume_mm,
)
from .profiles import module_capability, module_profiles, resolve_profile_id

__all__ = [
    "PRINTER_MAIN_MODES",
    "SCHEMA",
    "catalog_path",
    "filter_gadgets",
    "filter_modules",
    "load_all_gadgets",
    "load_catalog",
    "load_gadgets",
    "load_laser_gadgets",
    "load_module_profiles",
    "load_printer_gadgets",
    "module_capability",
    "module_profiles",
    "resolve_build_volume_mm",
    "resolve_profile_id",
]
