"""Put an animation-only Blender USD export into a known-good USDZ skeleton shell.

Usage: python script/repackage-pet-action-usdz.py CANDIDATE.usdc TEMPLATE.usdz OUTPUT.usdz

The source export may be structurally invalid for ARKit when Blender omits the
SkelRoot around an armature-only export. This copies only its SkelAnimation
into a template that already passes usdchecker. The caller must run usdchecker
and the bind/parity audits on the result.
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path


def animation_block(source: str) -> tuple[str, int, int]:
    matches = list(re.finditer(r'(?m)^\s*def SkelAnimation "[^"]+"\s*\{', source))
    if len(matches) != 1:
        raise ValueError(f"Expected one SkelAnimation, found {len(matches)}")
    match = matches[0]
    depth = 1
    index = match.end()
    while depth and index < len(source):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
        index += 1
    if depth:
        raise ValueError("Unclosed SkelAnimation block")
    return source[match.start():index], match.start(), index


def joint_list(block: str) -> str:
    match = re.search(r'uniform token\[\] joints\s*=\s*(\[[^\]]+\])', block)
    if not match:
        raise ValueError("SkelAnimation joint list missing")
    return match.group(1)


def replace_animation_binding(template_text: str, template_name: str,
                              source_name: str) -> str:
    """Point the template skeleton at the candidate's animation prim name."""
    if source_name == template_name:
        return template_text
    pattern = (r'(rel skel:animationSource\s*=\s*<[^>]*\/)'
               + re.escape(template_name) + r'(>)')
    updated, count = re.subn(
        pattern,
        lambda match: match.group(1) + source_name + match.group(2),
        template_text,
    )
    if count != 1:
        raise ValueError(f"Expected one skeleton animation binding, found {count}")
    return updated


def repackage(candidate: Path, template: Path, output: Path) -> None:
    if output.exists():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory(prefix="wb-action-repackage-") as scratch:
        work = Path(scratch)
        candidate_text = subprocess.check_output(["usdcat", str(candidate)], text=True)
        template_text = subprocess.check_output(["usdcat", str(template)], text=True)
        source_block, _, _ = animation_block(candidate_text)
        template_block, start, end = animation_block(template_text)
        if joint_list(source_block) != joint_list(template_block):
            raise ValueError("Candidate and template animation joints differ")
        template_name = re.search(r'def SkelAnimation "([^"]+)"', template_block).group(1)
        source_name = re.search(r'def SkelAnimation "([^"]+)"', source_block).group(1)
        patched = work / "action.usda"
        assembled = template_text[:start] + source_block + template_text[end:]
        patched.write_text(replace_animation_binding(assembled, template_name,
                                                     source_name))
        payload = work / "action.usdc"
        subprocess.run(["usdcat", str(patched), "-o", str(payload)], check=True)
        output.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["usdzip", "-a", str(payload), str(output)], check=True)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    repackage(*(Path(argument).resolve() for argument in sys.argv[1:]))
