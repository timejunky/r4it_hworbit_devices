"""Load the consolidated gadget catalog."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

SCHEMA = "r4it.laser_lib_gadgets.v2"
PRINTER_MAIN_MODES = ("fdm", "msla", "sla", "sls", "metal")


_ENV_VARS = ("R4IT_HWORBIT_DEVICES", "R4IT_LASER_LIB_GADGETS")
_REPO_DIRS = ("r4it_hworbit_devices", "r4it_laser_lib_gadgets")


def catalog_path() -> Path:
    """Return the gadgets JSON path from env, freeze bundle, or this repository."""

    for var in _ENV_VARS:
        env = os.environ.get(var, "").strip()
        if env:
            path = Path(env)
            if path.is_file():
                return path
            nested = path / "data" / "gadgets.json"
            if nested.is_file():
                return nested
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        for repo_dir in _REPO_DIRS:
            frozen = Path(meipass) / repo_dir / "data" / "gadgets.json"
            if frozen.is_file():
                return frozen
    here = Path(__file__).resolve()
    library_root = here.parents[2]
    candidate = library_root / "data" / "gadgets.json"
    if candidate.is_file():
        return candidate
    for parent in here.parents:
        for repo_dir in _REPO_DIRS:
            nested = parent / repo_dir / "data" / "gadgets.json"
            if nested.is_file():
                return nested
    raise FileNotFoundError("r4it_hworbit_devices data/gadgets.json")


def load_catalog() -> dict[str, Any]:
    """Return the gadgets catalog payload."""

    payload = json.loads(catalog_path().read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("gadgets.json must be an object")
    return payload


def load_all_gadgets() -> list[dict[str, Any]]:
    """Return every gadget row (laser, printer, CNC, combi) from the shared catalog."""

    gadgets = load_catalog().get("gadgets", [])
    if not isinstance(gadgets, list):
        raise ValueError("gadgets.json gadgets must be a list")
    return gadgets


def _device_main_modes(gadget: dict[str, Any]) -> set[str]:
    modes = gadget.get("main_modes")
    if isinstance(modes, list) and modes:
        return {str(m).strip().lower() for m in modes if str(m).strip()}
    if gadget.get("modules"):
        return {"laser"}
    return set()


def _device_heads(gadget: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for key in ("modules", "toolheads"):
        items = gadget.get(key)
        if isinstance(items, list):
            out.extend(m for m in items if isinstance(m, dict))
    return out


def load_gadgets(*, include_all: bool = False) -> list[dict[str, Any]]:
    """Return gadget rows. Default returns laser-capable devices for v1 compatibility."""

    all_rows = load_all_gadgets()
    if include_all:
        return all_rows
    return [row for row in all_rows if "laser" in _device_main_modes(row) and row.get("modules")]


def load_laser_gadgets() -> list[dict[str, Any]]:
    """Return gadgets that expose at least one laser module."""

    return load_gadgets(include_all=False)


def load_printer_gadgets(
    main_modes: tuple[str, ...] | None = None,
    *,
    feedstock_form: str | None = None,
) -> list[dict[str, Any]]:
    """Return gadgets with 3D-printer toolheads matching the requested mode(s) and feedstock."""

    wanted = {m.strip().lower() for m in (main_modes or PRINTER_MAIN_MODES)}
    want_form = feedstock_form.strip().lower() if feedstock_form else None
    matched: list[dict[str, Any]] = []
    for row in load_all_gadgets():
        heads = row.get("toolheads")
        if not isinstance(heads, list) or not heads:
            continue
        for head in heads:
            hm = str(head.get("main_mode") or "").strip().lower()
            if hm not in wanted:
                continue
            if want_form:
                forms = {str(f).strip().lower() for f in (head.get("feedstock_forms") or [])}
                if want_form not in forms:
                    continue
            matched.append(row)
            break
    return matched


def filter_modules(
    gadget: dict[str, Any],
    *,
    main_mode: str | None = None,
    sub_mode: str | None = None,
) -> list[dict[str, Any]]:
    """Filter modules and toolheads on a single gadget by main_mode / sub_mode."""

    want_main = main_mode.strip().lower() if main_mode else None
    want_sub = sub_mode.strip().lower() if sub_mode else None
    out: list[dict[str, Any]] = []
    for head in _device_heads(gadget):
        hm = str(head.get("main_mode") or "laser").strip().lower()
        if want_main and hm != want_main:
            continue
        if want_sub:
            sm = str(head.get("sub_mode") or "").strip().lower()
            sms = {str(x).strip().lower() for x in (head.get("sub_modes") or [])}
            if want_sub != sm and want_sub not in sms:
                continue
        out.append(head)
    return out


def filter_gadgets(
    *,
    main_mode: str | None = None,
    main_modes: tuple[str, ...] | None = None,
    sub_mode: str | None = None,
    feedstock_form: str | None = None,
    vendor: str | None = None,
    combi_only: bool = False,
    required_options: tuple[str, ...] = (),
) -> list[dict[str, Any]]:
    """Query devices across modes, sub-modes, feedstock forms, vendors, and option flags."""

    want_modes = (
        {m.strip().lower() for m in main_modes}
        if main_modes
        else ({main_mode.strip().lower()} if main_mode else None)
    )
    want_sub = sub_mode.strip().lower() if sub_mode else None
    want_form = feedstock_form.strip().lower() if feedstock_form else None
    want_vendor = vendor.strip().casefold() if vendor else None
    result: list[dict[str, Any]] = []
    for row in load_all_gadgets():
        if combi_only and not bool(row.get("is_combi")):
            continue
        if want_vendor and str(row.get("vendor") or "").casefold() != want_vendor:
            continue
        if want_modes and not (_device_main_modes(row) & want_modes):
            continue
        opts = row.get("options") if isinstance(row.get("options"), dict) else {}
        if any(not opts.get(opt) for opt in required_options):
            continue
        if want_sub or want_form:
            ok = False
            for head in _device_heads(row):
                if want_modes and str(head.get("main_mode") or "laser").strip().lower() not in want_modes:
                    continue
                if want_sub:
                    sm = str(head.get("sub_mode") or "").strip().lower()
                    sms = {str(x).strip().lower() for x in (head.get("sub_modes") or [])}
                    if want_sub != sm and want_sub not in sms:
                        continue
                if want_form:
                    forms = {str(f).strip().lower() for f in (head.get("feedstock_forms") or [])}
                    if want_form not in forms:
                        continue
                ok = True
                break
            if not ok:
                continue
        result.append(row)
    return result


def resolve_build_volume_mm(
    gadget: dict[str, Any],
    module_id: str | None = None,
) -> tuple[float, float, float]:
    """Return (X, Y, Z) build volume in mm for a gadget or specific toolhead."""

    if module_id:
        for head in _device_heads(gadget):
            if str(head.get("module_id") or "") == module_id:
                bv = (head.get("specification") or {}).get("build_volume_mm")
                if isinstance(bv, dict):
                    return (float(bv.get("x", 0.0)), float(bv.get("y", 0.0)), float(bv.get("z", 0.0)))
    bv = gadget.get("build_volume_mm")
    if isinstance(bv, dict):
        return (float(bv.get("x", 0.0)), float(bv.get("y", 0.0)), float(bv.get("z", 0.0)))
    return (float(gadget.get("bed_width_mm") or 0.0), float(gadget.get("bed_height_mm") or 0.0), 0.0)


def load_module_profiles() -> list[dict[str, Any]]:
    """Return shared module class profiles."""

    profiles = load_catalog().get("module_profiles", [])
    if not isinstance(profiles, list):
        raise ValueError("gadgets.json module_profiles must be a list")
    return profiles
