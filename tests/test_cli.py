# SPDX-License-Identifier: ISC
#
# ISC License
#
# Copyright (c) 2023, Timothée Mazzucotelli and contributors
#
# Permission to use, copy, modify, and/or distribute this software for any
# purpose with or without fee is hereby granted, provided that the above
# copyright notice and this permission notice appear in all copies.
#
# THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
# WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
# MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
# ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
# WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
# ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
# OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.

"""Tests for the CLI."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

import pytest

from pypi_insiders import main
from pypi_insiders._internal import cli, debug
from pypi_insiders._internal.repos import RepositoryConfig

if TYPE_CHECKING:
    from pathlib import Path


def test_main() -> None:
    """Return an error when no command is given."""
    assert main([]) == 1


def test_show_help(capsys: pytest.CaptureFixture) -> None:
    """Show help.

    Parameters:
        capsys: Pytest fixture to capture output.
    """
    with pytest.raises(SystemExit):
        main(["-h"])
    captured = capsys.readouterr()
    assert "pypi-insiders" in captured.out


@pytest.mark.xfail
def test_server_commands() -> None:
    """Server commands."""
    assert main(["server", "start", "--port=31412"]) == 0
    time.sleep(5)
    assert main(["server", "status", "--port=31412"]) == 0
    assert main(["server", "stop", "--port=31412"]) == 0
    time.sleep(5)
    assert main(["server", "status", "--port=31412"]) == 0


@pytest.mark.xfail
def test_watcher_commands(tmp_path: Path) -> None:
    """Watcher commands.

    Parameters:
        tmp_path: A temporary directory path.
    """
    assert (
        main(
            [
                "watcher",
                "start",
                f"--conf-path={tmp_path / 'repos.json'}",
                f"--repo-dir={tmp_path / 'repos'}",
                "--index-url=http://localhost:9999",
                "--sleep=10",
            ],
        )
        == 0
    )
    time.sleep(5)
    assert main(["watcher", "status"]) == 0
    assert main(["watcher", "stop"]) == 0
    assert main(["watcher", "status"]) == 0


@pytest.mark.xfail
def test_update_command(tmp_path: Path) -> None:
    """Update command.

    Parameters:
        tmp_path: A temporary directory path.
    """
    main(
        [
            "repos",
            "add",
            "pawamoy-insiders/pypi-insiders:pypi-insiders",
            f"--conf-path={tmp_path / 'repos.json'}",
        ],
    )
    main(["server", "start", "--port=31413", f"--dist-dir={tmp_path / 'dists'}"])
    time.sleep(5)
    assert (
        main(
            [
                "update",
                f"--conf-path={tmp_path / 'repos.json'}",
                f"--repo-dir={tmp_path / 'repos'}",
                "--index-url=http://localhost:31413",
            ],
        )
        == 0
    )
    main(["server", "stop", "--port=31413"])


def test_repos_commands(tmp_path: Path) -> None:
    """Repos commands.

    Parameters:
        tmp_path: A temporary directory path.
    """
    assert (
        main(
            [
                "repos",
                "add",
                "namespace/project1:package1",
                "namespace/project2:package2",
                f"--conf-path={tmp_path / 'repos.json'}",
            ],
        )
        == 0
    )
    assert main(["repos", "list", f"--conf-path={tmp_path / 'repos.json'}"]) == 0
    assert (
        main(
            [
                "repos",
                "remove",
                "namespace/project1",
                f"--conf-path={tmp_path / 'repos.json'}",
                f"--repo-dir={tmp_path / 'repos'}",
                f"--dist-dir={tmp_path / 'dists'}",
            ],
        )
        == 0
    )


def test_repos_remove_distributions(tmp_path: Path) -> None:
    """Remove distributions for the configured package names, preserving other files."""
    config = RepositoryConfig(tmp_path / "repos.json")
    config.save_repositories(
        {
            "namespace/project1": "My..Package",
            "namespace/project2": "another-package",
            "namespace/project3": "my-package-extra",
        },
    )
    repo_dir = tmp_path / "repos"
    for repo in config.get_repositories():
        (repo_dir / repo).mkdir(parents=True)

    # All versions and normalized spellings belong to the removed packages.
    dist_dir = tmp_path / "dists"
    dist_dir.mkdir()
    removed_files = [
        "my_package-1.0-py3-none-any.whl",
        "my_package-2.0-1-py3-none-any.whl",
        "My.Package-1.0.tar.gz",
        "my-package-2.0.zip",
        "another_package-1.0-py3-none-any.whl",
        "another_package-1.0.tar.gz",
    ]
    kept_files = [
        "my_package_extra-1.0-py3-none-any.whl",
        "my-package-extra-1.0.tar.gz",
        "unrelated-1.0.tar.gz",
        "my-package-not-a-version.tar.gz",
        "my_package-invalid.whl",
        "my-package-notes.txt",
    ]
    for filename in removed_files + kept_files:
        (dist_dir / filename).touch()

    # A directory with a distribution filename must survive cleanup.
    kept_directory = dist_dir / "my_package-3.0-py3-none-any.whl"
    kept_directory.mkdir()

    # The local index can also serve distributions from subdirectories.
    nested_directory = dist_dir / "nested"
    nested_directory.mkdir()
    nested_distribution = nested_directory / "my_package-4.0.tar.gz"
    nested_distribution.touch()

    result = main(
        [
            "repos",
            "remove",
            "namespace/project1",
            "namespace/project2",
            "namespace/unknown",
            f"--conf-path={config.conf_path}",
            f"--repo-dir={repo_dir}",
            f"--dist-dir={dist_dir}",
        ],
    )

    assert result == 0
    assert config.get_repositories() == {"namespace/project3": "my-package-extra"}
    assert not (repo_dir / "namespace/project1").exists()
    assert not (repo_dir / "namespace/project2").exists()
    assert (repo_dir / "namespace/project3").is_dir()
    assert all(not (dist_dir / filename).exists() for filename in removed_files)
    assert all((dist_dir / filename).is_file() for filename in kept_files)
    assert kept_directory.is_dir()
    assert not nested_distribution.exists()


@pytest.mark.parametrize("dist_dir_exists", [False, True])
def test_repos_remove_default_distributions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, dist_dir_exists: bool
) -> None:
    """Use the default distribution directory, even when it does not exist yet."""
    config = RepositoryConfig(tmp_path / "repos.json")
    config.add_repositories({"namespace/project": "package"})
    dist_dir = tmp_path / "dists"
    monkeypatch.setattr(cli, "DEFAULT_DIST_DIR", dist_dir)
    if dist_dir_exists:
        dist_dir.mkdir()
        (dist_dir / "package-1.0.tar.gz").touch()

    result = main(
        [
            "repos",
            "remove",
            "namespace/project",
            f"--conf-path={config.conf_path}",
            f"--repo-dir={tmp_path / 'repos'}",
        ],
    )

    assert result == 0
    assert config.get_repositories() == {}
    assert not (dist_dir / "package-1.0.tar.gz").exists()
    assert dist_dir.exists() == dist_dir_exists


def test_show_version(capsys: pytest.CaptureFixture) -> None:
    """Show version.

    Parameters:
        capsys: Pytest fixture to capture output.
    """
    with pytest.raises(SystemExit):
        main(["-V"])
    captured = capsys.readouterr()
    assert debug._get_version() in captured.out


def test_show_debug_info(capsys: pytest.CaptureFixture) -> None:
    """Show debug information.

    Parameters:
        capsys: Pytest fixture to capture output.
    """
    with pytest.raises(SystemExit):
        main(["--debug-info"])
    captured = capsys.readouterr().out.lower()
    assert "python" in captured
    assert "system" in captured
    assert "environment" in captured
    assert "packages" in captured
