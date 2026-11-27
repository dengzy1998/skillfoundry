"""Create deterministic tar.gz distributions of skill packages."""

from __future__ import annotations

import gzip
import os
import tarfile
from pathlib import Path, PureWindowsPath
from typing import Any

from .manifest import is_package_path


def pack_package(pkg: Any, out_path: str | Path) -> Path:
    """Write a stable archive containing package files in sorted order."""
    root = Path(pkg if isinstance(pkg, (str, os.PathLike)) else getattr(pkg, "root", pkg)).resolve()
    if not root.is_dir():
        raise ValueError(f"package root is not a directory: {root}")
    if not is_package_path(root.name):
        raise ValueError("unsafe archive root name")
    output = Path(out_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output_resolved = output.resolve()
    excluded_dirs = {".git", "__pycache__", "evidence"}

    paths: list[Path] = []
    for current, dirs, files in os.walk(root, topdown=True, followlinks=False):
        current_path = Path(current)
        rel_dir = current_path.relative_to(root)
        dirs[:] = sorted(
            name for name in dirs
            if name not in excluded_dirs
            and not (current_path / name).is_symlink()
        )
        for filename in sorted(files):
            path = current_path / filename
            rel = path.relative_to(root)
            if any(part in excluded_dirs for part in rel.parts):
                continue
            if path.suffix == ".pyc" or path.resolve() == output_resolved:
                continue
            if path.is_file() or path.is_symlink():
                if not is_package_path(rel.as_posix()):
                    raise ValueError(f"unsafe archive path: {rel}")
                if path.is_symlink():
                    link = os.readlink(path)
                    target = os.path.normpath(str(rel.parent / link))
                    if (Path(link).is_absolute() or PureWindowsPath(link).drive or "\\" in link or not is_package_path(target)
                            or not path.resolve().is_relative_to(root)):
                        raise ValueError(f"unsafe archive symlink: {rel}")
                paths.append(path)
    paths.sort(key=lambda path: path.relative_to(root).as_posix())

    with output.open("wb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w", format=tarfile.USTAR_FORMAT) as archive:
                for path in paths:
                    relative = path.relative_to(root).as_posix()
                    archive_name = f"{root.name}/{relative}"
                    if path.is_symlink():
                        info = tarfile.TarInfo(archive_name)
                        info.type = tarfile.SYMTYPE
                        info.linkname = os.readlink(path)
                        info.mode = 0o777
                        info.size = 0
                        source = None
                    else:
                        info = tarfile.TarInfo(archive_name)
                        info.size = path.stat().st_size
                        is_tool = relative.startswith("tools/")
                        executable = is_tool and path.suffix == ".sh"
                        if is_tool and not executable:
                            with path.open("rb") as probe:
                                executable = probe.read(2) == b"#!"
                        info.mode = 0o755 if executable else 0o644
                        source = path.open("rb")
                    info.mtime = 0
                    info.uid = 0
                    info.gid = 0
                    info.uname = ""
                    info.gname = ""
                    try:
                        archive.addfile(info, source)
                    finally:
                        if source is not None:
                            source.close()
    return output
