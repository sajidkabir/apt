#!/bin/sh
# Install Sajid Kabir tools through pipx, uv, or pip.
# Usage: ./install.sh [--list] [tool ...]
set -eu

TOOLS="counter-uas-sim drone-autonomy-sim drone-mission-planner e6b-flight-computer flight-log-analyzer isa-aero jarus-sora lidar-mission-planner metar-decoder-py naca-airfoil notam-decoder solar-uav-sim uav-link-budget"

if [ "${1:-}" = "--list" ]; then
    for t in $TOOLS; do echo "$t"; done
    exit 0
fi

if [ "$#" -eq 0 ]; then
    echo "Usage: $0 [--list] [tool ...]" >&2
    echo "Example: $0 isa-aero uav-link-budget" >&2
    exit 2
fi

for tool in "$@"; do
    case " $TOOLS " in
        *" $tool "*) ;;
        *)
            echo "Unknown tool: $tool" >&2
            echo "Run $0 --list" >&2
            exit 2
            ;;
    esac
done

if command -v pipx >/dev/null 2>&1; then
    for tool in "$@"; do pipx install "$tool"; done
elif command -v uv >/dev/null 2>&1; then
    for tool in "$@"; do uv tool install "$tool"; done
elif command -v python3 >/dev/null 2>&1; then
    echo "pipx and uv not found. Falling back to pip --user." >&2
    echo "On modern Ubuntu or Debian this may be blocked outside a venv." >&2
    python3 -m pip install --user "$@"
else
    echo "Need pipx, uv, or python3 to install." >&2
    exit 1
fi
