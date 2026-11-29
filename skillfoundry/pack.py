"""Create deterministic tar.gz distributions of skill packages."""

from __future__ import annotations

import gzip
import os
import tempfile
import tarfile
from pathlib import Path, PureWindowsPath
from typing import Any

from .manifest import is_package_path
from .package import collect_package_files
from .secret_scan import scan_files


def pack_package(pkg: Any, out_path: str | Path) -> Path:
    """Write a stable archive containing package files in sorted order."""
    try:
        root = Path(pkg if isinstance(pkg, (str, os.PathLike)) else getattr(pkg, "root", pkg)).resolve()
    except (OSError, RuntimeError) as exc:
        raise ValueError("package root cannot be resolved; check for a symlink loop") from exc
    if not root.is_dir():
        raise ValueError(f"package root is not a directory: {root}")
    if not is_package_path(root.name):
        raise ValueError("unsafe archive root name")
    output = Path(out_path)
    output_resolved = output.resolve()
    if output_resolved.is_relative_to(root) or (output.parent.resolve() / output.name).is_relative_to(root):
        raise ValueError("archive output must be outside the package directory; choose a sibling dist directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    paths, errors = collect_package_files(root)
    if errors:
        error = errors[0]
        if error.code == "symlink":
            raise ValueError(f"unsafe archive symlink: {error.path} ({error.message})")
        raise ValueError(f"unsafe archive path: {error.path} ({error.message})")
    paths = [path for path in paths if path.resolve() != output_resolved]
    secrets = scan_files(root, paths)
    if secrets:
        finding = secrets[0]
        raise ValueError(
            f"refusing to package possible {finding.kind} at {finding.path}:{finding.line}; "
            "remove it or replace it with a non-sensitive placeholder"
        )
    paths.sort(key=lambda path: path.relative_to(root).as_posix())

    temporary: Path | None = None
    try:
        descriptor, temporary_name = tempfile.mkstemp(prefix=f".{output.name}.", suffix=".tmp", dir=output.parent)
        temporary = Path(temporary_name)
        with os.fdopen(descriptor, "wb") as raw:
            with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as compressed:
                with tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as archive:
                    for path in paths:
                        relative = path.relative_to(root).as_posix()
                        archive_name = f"{root.name}/{relative}"
                        if path.is_symlink():
                            link = os.readlink(path)
                            target = os.path.normpath(str(Path(relative).parent / link))
                            if (Path(link).is_absolute() or PureWindowsPath(link).drive or "\\" in link or not is_package_path(target)
                                    or not path.resolve().is_relative_to(root)):
                                raise ValueError(f"unsafe archive symlink: {relative}")
                            info = tarfile.TarInfo(archive_name)
                            info.type = tarfile.SYMTYPE
                            info.linkname = link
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
        os.replace(temporary, output)
    except BaseException:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
        raise
    return output
