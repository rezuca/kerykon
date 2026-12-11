Write-Host "Installing Kerykon..."
python -m pip install --upgrade pip | Out-Null
python -m pip install -e .
Write-Host "Done! Run 'kerykon setup' then 'kerykon'."
