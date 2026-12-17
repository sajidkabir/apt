#!/usr/bin/env python3
"""Build versatile local distribution bundle for Sajid's Python tools.

Outputs, under this directory:
  pool/main/.../*.deb          Debian/Ubuntu packages
  dists/stable/...             apt repository metadata (unsigned pilot)
  pyz/*.pyz                    single-file executable zipapps
  SHA256SUMS                   checksums for every .deb and .pyz
  manifest.json                machine-readable package list

Signing and public hosting are deliberately not done here. A public apt
repository needs a GPG signing key with a custody decision, plus a host.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import tomllib
import zipapp

HOME = pathlib.Path.home()
SRC_ROOT = HOME / "workspace/github"
OUT = pathlib.Path(__file__).resolve().parent
BUILD = OUT / ".build"

APT_DEPS = {
    "numpy": "python3-numpy",
    "matplotlib": "python3-matplotlib",
}
# PyPI names differ from local project names for these two.
PYPI_NAME = {
    "e6b": "e6b-flight-computer",
}


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def write(path: pathlib.Path, text: str, mode: int = 0o644) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(mode)


def main() -> int:
    if BUILD.exists():
        shutil.rmtree(BUILD)
    for sub in ("pool", "dists", "pyz"):
        p = OUT / sub
        if p.exists():
            shutil.rmtree(p)
    BUILD.mkdir(parents=True)

    manifest = []
    for repo in sorted(SRC_ROOT.iterdir()):
        pp = repo / "pyproject.toml"
        if not pp.is_file():
            continue
        proj = tomllib.loads(pp.read_text())["project"]
        name = proj["name"]
        version = proj["version"]
        desc = proj.get("description", name)
        scripts = proj.get("scripts") or {}
        deps = proj.get("dependencies") or []
        apt_deps = ["python3 (>= 3.10)"] + [APT_DEPS[d] for d in deps if d in APT_DEPS]
        src_pkgs = [p for p in (repo / "src").iterdir() if p.is_dir() and p.name != "__pycache__"]

        # ---- .deb staging ----
        stage = BUILD / f"{name}_{version}_all"
        (stage / "DEBIAN").mkdir(parents=True)
        dist_packages = stage / "usr/lib/python3/dist-packages"
        for pkg in src_pkgs:
            dest = dist_packages / pkg.name
            dest.mkdir(parents=True)
            for f in pkg.rglob("*.py"):
                if "__pycache__" in f.parts:
                    continue
                target = dest / f.relative_to(pkg)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, target)
                target.chmod(0o644)
        for cmd, entry in scripts.items():
            module, func = entry.split(":")
            write(
                stage / "usr/bin" / cmd,
                "#!/usr/bin/python3\n"
                "import sys\n"
                f"from {module} import {func}\n"
                'if __name__ == "__main__":\n'
                f"    sys.exit({func}())\n",
                0o755,
            )
        doc = stage / "usr/share/doc" / name
        doc.mkdir(parents=True)
        lic = repo / "LICENSE"
        if lic.exists():
            shutil.copy2(lic, doc / "copyright")
            (doc / "copyright").chmod(0o644)
        homepage = (proj.get("urls") or {}).get("Homepage", f"https://github.com/sajidkabir/{repo.name}")
        control = (
            f"Package: {name}\n"
            f"Version: {version}\n"
            "Section: science\n"
            "Priority: optional\n"
            "Architecture: all\n"
            f"Depends: {', '.join(apt_deps)}\n"
            "Maintainer: Sajid Kabir Saji <sajidkabirsaji@gmail.com>\n"
            f"Homepage: {homepage}\n"
            f"Description: {desc}\n"
        )
        write(stage / "DEBIAN/control", control)
        for d in stage.rglob("*"):
            if d.is_dir():
                d.chmod(0o755)
        deb_rel = pathlib.Path("pool/main") / name[0] / name / f"{name}_{version}_all.deb"
        deb_path = OUT / deb_rel
        deb_path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["dpkg-deb", "--build", "--root-owner-group", str(stage), str(deb_path)],
            check=True, capture_output=True, text=True,
        )

        # ---- .pyz zipapp per command ----
        pyz_files = []
        for cmd, entry in scripts.items():
            module, func = entry.split(":")
            app = BUILD / f"pyz-{cmd}"
            if app.exists():
                shutil.rmtree(app)
            app.mkdir(parents=True)
            for pkg in src_pkgs:
                dest = app / pkg.name
                dest.mkdir(parents=True)
                for f in pkg.rglob("*.py"):
                    if "__pycache__" in f.parts:
                        continue
                    target = dest / f.relative_to(pkg)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, target)
            write(
                app / "__main__.py",
                "import sys\n"
                f"from {module} import {func}\n"
                f"sys.exit({func}())\n",
            )
            pyz_path = OUT / "pyz" / f"{cmd}.pyz"
            pyz_path.parent.mkdir(parents=True, exist_ok=True)
            zipapp.create_archive(app, pyz_path, interpreter="/usr/bin/env python3", compressed=True)
            pyz_path.chmod(0o755)
            pyz_files.append(str(pyz_path.relative_to(OUT)))

        manifest.append({
            "package": name,
            "version": version,
            "repo": repo.name,
            "pypi": PYPI_NAME.get(name, name),
            "commands": sorted(scripts),
            "python_dependencies": deps,
            "apt_dependencies": apt_deps,
            "deb": str(deb_rel),
            "pyz": pyz_files,
            "description": desc,
        })
        print(f"built {name} {version} commands={sorted(scripts)} deps={deps}")

    # ---- apt repository metadata ----
    binary_all = OUT / "dists/stable/main/binary-all"
    binary_all.mkdir(parents=True)
    scan = subprocess.run(
        ["dpkg-scanpackages", "--multiversion", "pool", "/dev/null"],
        cwd=OUT, check=True, capture_output=True, text=True,
    )
    write(binary_all / "Packages", scan.stdout)
    with gzip.open(binary_all / "Packages.gz", "wt") as fh:
        fh.write(scan.stdout)
    release = subprocess.run(
        [
            "apt-ftparchive",
            "-o", "APT::FTPArchive::Release::Origin=Sajid Kabir Saji",
            "-o", "APT::FTPArchive::Release::Label=sajidkabir-tools",
            "-o", "APT::FTPArchive::Release::Suite=stable",
            "-o", "APT::FTPArchive::Release::Codename=stable",
            "-o", "APT::FTPArchive::Release::Architectures=all",
            "-o", "APT::FTPArchive::Release::Components=main",
            "-o", "APT::FTPArchive::Release::Description=Open-source drone and aviation tools by Sajid Kabir Saji",
            "release", "dists/stable",
        ],
        cwd=OUT, check=True, capture_output=True, text=True,
    )
    write(OUT / "dists/stable/Release", release.stdout)

    write(OUT / "manifest.json", json.dumps(manifest, indent=2) + "\n")
    sums = []
    for p in sorted(list(OUT.rglob("*.deb")) + list(OUT.rglob("*.pyz"))):
        sums.append(f"{sha256(p)}  {p.relative_to(OUT)}")
    write(OUT / "SHA256SUMS", "\n".join(sums) + "\n")
    shutil.rmtree(BUILD)
    print(f"done: {len(manifest)} packages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
