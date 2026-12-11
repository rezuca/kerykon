#!/usr/bin/env bash
set -e
echo "Installing Kerykon..."
python3 -m pip install --upgrade pip >/dev/null 2>&1 || true
python3 -m pip install -e .
echo "Done! Run 'kerykon setup' then 'kerykon'."
