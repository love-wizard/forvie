"""Keep the CI XCTest selection hook honest without launching a simulator."""

import json
import os
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]


def test_ios_test_script_passes_optional_test_selector(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "xcodegen").write_text("#!/bin/sh\nexit 0\n")
    (bin_dir / "xcodebuild").write_text(
        "#!/usr/bin/env python3\n"
        "import json, os, sys\n"
        "open(os.environ['XCODEBUILD_ARGS_FILE'], 'w').write(json.dumps(sys.argv[1:]))\n"
    )
    for name in ("xcodegen", "xcodebuild"):
        (bin_dir / name).chmod(0o755)

    selector = "WildboundUITests/LifeLabUITests/testBodyTapWagsSkinnedTail"
    args_file = tmp_path / "args.json"
    env = os.environ.copy()
    env.update(
        PATH=f"{bin_dir}:{env['PATH']}",
        WILDBOUND_SIMULATOR_UDID="00000000-0000-0000-0000-000000000001",
        WILDBOUND_ONLY_TESTING=selector,
        XCODEBUILD_ARGS_FILE=str(args_file),
    )
    subprocess.run(["bash", "script/test.sh"], cwd=REPO, env=env, check=True)
    args = json.loads(args_file.read_text())
    assert f"-only-testing:{selector}" in args
    assert "platform=iOS Simulator,id=00000000-0000-0000-0000-000000000001" in args

    env.pop("WILDBOUND_ONLY_TESTING")
    subprocess.run(["bash", "script/test.sh"], cwd=REPO, env=env, check=True)
    assert not any(arg.startswith("-only-testing:") for arg in json.loads(args_file.read_text()))


def test_ios_test_scheme_runs_without_lldb_attachment():
    project = (REPO / "apps/ios/project.yml").read_text()
    scheme = project.split("\nschemes:\n", 1)[1]
    assert "    test:\n      debugEnabled: false\n" in scheme
    generated = ET.parse(
        REPO / "apps/ios/Wildbound.xcodeproj/xcshareddata/xcschemes/Wildbound.xcscheme"
    ).getroot()
    test_action = generated.find("TestAction")
    assert test_action is not None
    assert test_action.attrib["selectedDebuggerIdentifier"] == ""
    assert test_action.attrib["selectedLauncherIdentifier"] == (
        "Xcode.IDEFoundation.Launcher.PosixSpawn"
    )
