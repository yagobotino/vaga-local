$ErrorActionPreference = "Stop"
python -m pip install -e ".[build]"
if ($LASTEXITCODE -ne 0) { throw "Installation failed" }
python -m PyInstaller --noconfirm --windowed --onedir --name VagaLocal --paths src --collect-all jobspy --copy-metadata python-jobspy run.py
if ($LASTEXITCODE -ne 0) { throw "Build failed" }
Copy-Item LICENSE dist/VagaLocal/LICENSE.txt
Copy-Item THIRD_PARTY_NOTICES.md dist/VagaLocal/THIRD_PARTY_NOTICES.md
Write-Host "Build: dist/VagaLocal/VagaLocal.exe. Distribute the entire folder."
