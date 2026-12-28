"""Install universal wheels for native dependencies used by the Mac application."""

from __future__ import annotations

import importlib.metadata
from pathlib import Path
import subprocess
import sys


def run(*arguments: str) -> None:
    subprocess.run(arguments, check=True)


def main() -> None:
    if sys.platform != "darwin":
        raise SystemExit("Prepare universal dependencies on macOS.")
    executable = Path(sys.executable).resolve()
    run("lipo", str(executable), "-verify_arch", "x86_64", "arm64")
    root = Path(__file__).resolve().parents[1]
    wheel_root = root / "build" / "universal-wheels"
    merged_directory = wheel_root / "merged"
    merged_directory.mkdir(parents=True, exist_ok=True)
    for package in ("cffi", "psutil", "Pillow"):
        version = importlib.metadata.version(package)
        wheels: list[Path] = []
        for architecture in ("x86_64", "arm64"):
            destination = wheel_root / package / architecture
            destination.mkdir(parents=True, exist_ok=True)
            run(
                sys.executable, "-m", "pip", "download", "--no-deps",
                "--only-binary=:all:", "--python-version", "3.13",
                "--implementation", "cp", "--platform",
                f"macosx_13_0_{architecture}", "--dest", str(destination),
                f"{package}=={version}",
            )
            candidates = list(destination.glob("*.whl"))
            if len(candidates) != 1:
                raise RuntimeError(f"Expected one {architecture} wheel for {package}")
            wheels.append(candidates[0])
        before = set(merged_directory.glob("*.whl"))
        run(
            str(Path(sys.executable).parent / "delocate-merge"),
            str(wheels[0]), str(wheels[1]), "--wheel-dir", str(merged_directory),
        )
        merged = set(merged_directory.glob("*.whl")) - before
        if len(merged) != 1:
            raise RuntimeError(f"Expected one merged wheel for {package}")
        run(
            sys.executable, "-m", "pip", "install", "--no-deps",
            "--force-reinstall", str(merged.pop()),
        )


if __name__ == "__main__":
    main()
