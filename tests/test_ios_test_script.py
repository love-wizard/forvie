"""Keep the CI XCTest selection hook honest without launching a simulator."""

import json
import os
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from script.list_ios_ui_tests import list_ui_tests


REPO = Path(__file__).resolve().parents[1]


def test_ios_test_script_passes_optional_test_selector(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "xcodegen").write_text("#!/bin/sh\nexit 0\n")
    (bin_dir / "xcodebuild").write_text(
        "#!/usr/bin/env python3\n"
        "import json, os, sys\n"
        "open(os.environ['XCODEBUILD_ARGS_FILE'], 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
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
    calls = [json.loads(line) for line in args_file.read_text().splitlines()]
    assert len(calls) == 1
    args = calls[0]
    assert f"-only-testing:{selector}" in args
    assert "platform=iOS Simulator,id=00000000-0000-0000-0000-000000000001" in args

    args_file.unlink()
    env.pop("WILDBOUND_ONLY_TESTING")
    subprocess.run(["bash", "script/test.sh"], cwd=REPO, env=env, check=True)
    calls = [json.loads(line) for line in args_file.read_text().splitlines()]
    expected = list_ui_tests(REPO / "apps/ios/WildboundUITests")
    assert calls[0].count("-only-testing:WildboundTests") == 1
    assert len(calls) == 1 + (len(expected) + 11) // 12
    actual = [
        arg.removeprefix("-only-testing:")
        for call in calls[1:]
        for arg in call if arg.startswith("-only-testing:")
    ]
    assert sorted(actual) == expected
    assert all(
        1 <= sum(arg.startswith("-only-testing:") for arg in call) <= 12
        for call in calls[1:]
    )


def test_ui_test_discovery_rejects_empty_or_duplicate_methods(tmp_path):
    source = tmp_path / "LifeLabUITests.swift"
    source.write_text("final class LifeLabUITests: XCTestCase {\nfunc testTap() {}\n}")
    assert list_ui_tests(tmp_path) == ["WildboundUITests/LifeLabUITests/testTap"]
    source.write_text("final class LifeLabUITests: XCTestCase {}")
    try:
        list_ui_tests(tmp_path)
    except ValueError as error:
        assert "No XCTest UI methods" in str(error)
    else:
        raise AssertionError("Empty UI test target must fail discovery")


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
