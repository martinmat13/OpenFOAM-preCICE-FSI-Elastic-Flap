#!/usr/bin/env python3

"""Validate tracked case inputs without requiring installed solver software."""

from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parent.parent
CASE = ROOT / "cases" / "reference_perpendicular_flap"
SOLID = CASE / "solid-calculix"

REQUIRED_FILES = (
    "precice-config.xml",
    "fluid-openfoam/0/U",
    "fluid-openfoam/0/p",
    "fluid-openfoam/0/phi",
    "fluid-openfoam/0/pointDisplacement",
    "fluid-openfoam/constant/dynamicMeshDict",
    "fluid-openfoam/constant/transportProperties",
    "fluid-openfoam/constant/turbulenceProperties",
    "fluid-openfoam/system/blockMeshDict",
    "fluid-openfoam/system/controlDict",
    "fluid-openfoam/system/decomposeParDict",
    "fluid-openfoam/system/fvSchemes",
    "fluid-openfoam/system/fvSolution",
    "fluid-openfoam/system/preciceDict",
    "solid-calculix/all.msh",
    "solid-calculix/config.yml",
    "solid-calculix/fix1_beam.nam",
    "solid-calculix/flap.inp",
    "solid-calculix/interface_beam.nam",
)


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def parse_precice_config(path: Path) -> ET.Element:
    text = path.read_text(encoding="utf-8")
    prefixes = set(re.findall(r"<\/?([A-Za-z_][\w.-]*):", text))
    # Bind preCICE's tag prefixes for ElementTree without changing the source config.
    root_tag = re.search(r"<precice-configuration\b[^>]*>", text)
    if root_tag is None:
        fail(f"{path.relative_to(ROOT)} has no precice-configuration root")

    opening_tag = root_tag.group(0)
    declarations = "".join(
        f' xmlns:{prefix}="urn:precice:{prefix}"'
        for prefix in sorted(prefixes)
        if not re.search(rf"\bxmlns:{re.escape(prefix)}\s*=", opening_tag)
    )
    parseable_text = text.replace(
        opening_tag, opening_tag[:-1] + declarations + ">", 1
    )
    try:
        return ET.fromstring(parseable_text)
    except ET.ParseError as error:
        fail(f"{path.relative_to(ROOT)} is not well-formed: {error}")


def local_name(element: ET.Element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def validate_precice_config(path: Path) -> None:
    root = parse_precice_config(path)
    participants = {
        element.get("name")
        for element in root.iter()
        if local_name(element) == "participant"
    }
    if participants != {"Fluid", "Solid"}:
        fail(f"expected Fluid and Solid participants, found {sorted(participants)}")

    mesh_names = {
        element.get("name")
        for element in root.iter()
        if local_name(element) == "mesh"
    }
    if not {"Fluid-Mesh", "Solid-Mesh"}.issubset(mesh_names):
        fail("preCICE config must define Fluid-Mesh and Solid-Mesh")

    data_names = {
        element.get("name")
        for element in root.iter()
        if local_name(element) in {"scalar", "vector"}
    }
    if not {"Force", "Displacement"}.issubset(data_names):
        fail("preCICE config must define Force and Displacement data")

    if not any(local_name(element) == "watch-point" for element in root.iter()):
        fail("preCICE config must define the flap-tip watchpoint")


def validate_calculix_includes() -> None:
    input_file = SOLID / "flap.inp"
    include_lines = re.findall(
        r"^\s*\*INCLUDE\s*,\s*INPUT\s*=\s*([^,\s]+)",
        input_file.read_text(encoding="utf-8"),
        flags=re.IGNORECASE | re.MULTILINE,
    )
    if not include_lines:
        fail("solid-calculix/flap.inp has no *INCLUDE entries")

    for included_file in include_lines:
        target = (SOLID / included_file).resolve()
        if not target.is_relative_to(SOLID.resolve()):
            fail(f"CalculiX include escapes the case directory: {included_file}")
        if not target.is_file():
            fail(f"CalculiX input includes missing file: {included_file}")


def main() -> None:
    missing = [path for path in REQUIRED_FILES if not (CASE / path).is_file()]
    if missing:
        fail("missing required case inputs: " + ", ".join(missing))

    validate_precice_config(CASE / "precice-config.xml")
    validate_calculix_includes()
    print("Case inputs and preCICE configuration are valid.")


if __name__ == "__main__":
    main()
