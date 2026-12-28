#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

python3 -c 'import tkinter'
python3 project.py
python3 -m PyInstaller --noconfirm --clean --onefile --name ShapeStudio \
  --add-data "index.html:." --add-data "style.css:." \
  --add-data "app.js:." --add-data "lang.js:." --add-data "build/release-tag.txt:." studio.py
./dist/ShapeStudio --self-test
echo "Ready: $PWD/dist/ShapeStudio"
