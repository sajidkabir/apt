# Sajid Kabir tools, versatile install bundle

Open-source drone and aviation tools by Sajid Kabir Saji.
Web versions: https://sajidkabir.com/tools

## Install routes

### 1. pipx or uv (recommended for Python users, all 13 tools)

```bash
pipx install isa-aero
pipx install uav-link-budget
pipx install jarus-sora
# or
uv tool install isa-aero
```

pipx and uv give each tool its own isolated environment and put the
command on your PATH. This avoids the modern Ubuntu and Debian block on
plain system-wide `pip install`.

Plain pip still works inside a virtual environment:

```bash
pip install isa-aero
```

PyPI names: counter-uas-sim, drone-autonomy-sim, drone-mission-planner,
e6b-flight-computer, flight-log-analyzer, isa-aero, jarus-sora, lidar-mission-planner,
metar-decoder-py, naca-airfoil, notam-decoder, solar-uav-sim,
uav-link-budget.

### 2. apt repository (Debian and Ubuntu)

One-time setup:

```bash
curl -fsSL https://sajidkabir.github.io/apt/sajidkabir-tools.gpg | sudo gpg --dearmor -o /usr/share/keyrings/sajidkabir-tools.gpg
echo "deb [signed-by=/usr/share/keyrings/sajidkabir-tools.gpg] https://sajidkabir.github.io/apt stable main" | sudo tee /etc/apt/sources.list.d/sajidkabir-tools.list
sudo apt update
sudo apt install isa-aero uav-link-budget jarus-sora
```

Repository signing key fingerprint:
4728 15E9 36D2 B828 1AB5 6420 D227 4444 1B52 85E0

### 3. Single .deb file (Debian and Ubuntu, no repository)

```bash
sudo apt install ./isa-aero_1.1.0_all.deb
isa-aero at --altitude 11000
```

### 4. Single-file .pyz (any system with Python 3.10 or newer)

```bash
chmod +x isa-aero.pyz
./isa-aero.pyz at --altitude 11000
```

Pure-Python tools are fully standalone as .pyz files. counter-uas,
naca-airfoil, and solar-uav-sim also need NumPy, and the last two also
need Matplotlib, installed on the system.

### 5. install.sh

```bash
./install.sh isa-aero uav-link-budget
./install.sh --list
```

The script uses pipx if present, else uv, else pip with `--user`.
It covers all 13 tools through PyPI, including metar-decoder-py.

## Coverage and honest status

- .deb and .pyz built for 12 tools (11 on 17 Dec 2026, flight-log-analyzer added 18 Dec 2026):
  counter-uas-sim, drone-autonomy-sim, drone-mission-planner, e6b,
  isa-aero, jarus-sora, lidar-mission-planner, naca-airfoil,
  notam-decoder, solar-uav-sim, uav-link-budget.
- metar-decoder-py is not in the .deb or .pyz set yet because its Python
  source is not in the local workspace. It is installable through
  pip, pipx, and uv today.
- apt metadata verified locally: `apt-get update` against the file
  repository, `apt-cache policy` shows the candidates, and a dry-run
  install of isa-aero, uav-link-budget, and jarus-sora resolves cleanly.
- Not done yet: Homebrew tap, RPM and AUR packages, Snap and Flatpak.
  Those are extra channels to add only if real users ask, because every
  channel is maintenance on each release.

## Rebuild

```bash
python3 build.py
```

This rebuilds every .deb, every .pyz, the apt metadata, manifest.json,
and SHA256SUMS from the local tool repositories.
