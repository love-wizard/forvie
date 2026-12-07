"""Rename one USD Skeleton prim and every path that points to it.

Usage: python script/rename-pet-skeleton-prim.py INPUT.usdz OLD_NAME NEW_NAME OUTPUT.usdz

This changes the skeleton prim path, not joint names, rest transforms, skin
weights, mesh geometry, materials, or animation samples. Audit those separately
and load the result in RealityKit before using it in the App.
"""

import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


def rename_skeleton(text: str, old: str, new: str) -> str:
    for name in (old, new):
        if not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", name):
            raise ValueError(f"Invalid USD prim name: {name}")
    if old == new:
        raise ValueError("Skeleton names must differ")
    declaration = f'def Skeleton "{old}"'
    if text.count(declaration) != 1:
        raise ValueError(f"Expected one source Skeleton declaration: {old}")
    if f'def Skeleton "{new}"' in text:
        raise ValueError(f"Target Skeleton already exists: {new}")
    # USD paths contain /old/ or /old>; avoid replacing similar prim names.
    path = re.compile(r"(?<=/)" + re.escape(old) + r"(?=/|>)")
    patched, path_count = path.subn(new, text)
    if path_count < 2:
        raise ValueError("Skeleton must have at least an animation and mesh binding")
    return patched.replace(declaration, f'def Skeleton "{new}"', 1)


def repackage(source: Path, old: str, new: str, output: Path) -> None:
    if source.resolve() == output.resolve() or output.exists():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory(prefix="wb-skeleton-rename-") as scratch:
        work = Path(scratch)
        with zipfile.ZipFile(source) as archive:
            entries = archive.namelist()
            roots = [name for name in entries if name.endswith(".usdc") and "/" not in name]
            if len(roots) != 1:
                raise ValueError(f"Expected one root USDC layer, found {roots}")
            for name in entries:
                target = (work / name).resolve()
                if not target.is_relative_to(work.resolve()):
                    raise ValueError(f"Unsafe USDZ path: {name}")
                archive.extract(name, work)
        root = work / roots[0]
        original = subprocess.check_output(["usdcat", str(root)], text=True)
        patched = work / "renamed.usda"
        patched.write_text(rename_skeleton(original, old, new))
        subprocess.run(["usdcat", str(patched), "-o", str(root)], check=True)
        patched.unlink()
        output.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["usdzip", "-a", root.name, str(output.resolve())],
                       cwd=work, check=True)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    repackage(Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4]))
