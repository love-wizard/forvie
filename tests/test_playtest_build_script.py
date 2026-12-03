"""The phone playtest must omit art debug controls while keeping limited signing."""

import json
import os
import subprocess
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]


def test_playtest_script_builds_and_verifies_release_app(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "xcodegen").write_text("#!/bin/sh\nexit 0\n")
    (bin_dir / "xcodebuild").write_text(
        "#!/usr/bin/env python3\n"
        "import json, os, shutil, sys\n"
        "from pathlib import Path\n"
        "args = sys.argv[1:]\n"
        "Path(os.environ['XCODEBUILD_ARGS_FILE']).write_text(json.dumps(args))\n"
        "app = Path(os.environ['WILDBOUND_PLAYTEST_DERIVED_DATA']) / "
        "'Build/Products/Release-iphoneos/WildboundApp.app'\n"
        "app.mkdir(parents=True)\n"
        "shutil.copy(Path(os.environ['WILDBOUND_PLAYTEST_BUILD_ROOT']) / "
        "'PlaytestInfo.plist', app / 'Info.plist')\n"
    )
    (bin_dir / "codesign").write_text(
        "#!/bin/sh\n"
        "if [ \"$1\" = \"--verify\" ]; then exit 0; fi\n"
        "if [ \"$1\" = \"-d\" ]; then exit 0; fi\n"
        "exit 1\n"
    )
    for name in ("xcodegen", "xcodebuild", "codesign"):
        (bin_dir / name).chmod(0o755)

    args_file = tmp_path / "args.json"
    env = os.environ.copy()
    env.update(
        PATH=f"{bin_dir}:{env['PATH']}",
        WILDBOUND_PLAYTEST_BUILD_ROOT=str(tmp_path / "project"),
        WILDBOUND_PLAYTEST_DERIVED_DATA=str(tmp_path / "derived"),
        XCODEBUILD_ARGS_FILE=str(args_file),
    )
    result = subprocess.run(
        ["bash", "script/build-playtest.sh"], cwd=REPO, env=env,
        check=True, text=True, capture_output=True,
    )
    args = json.loads(args_file.read_text())
    assert args[args.index("-configuration") + 1] == "Release"
    assert result.stdout.strip() == str(
        tmp_path / "derived/Build/Products/Release-iphoneos/WildboundApp.app"
    )
