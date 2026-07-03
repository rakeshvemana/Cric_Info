$ErrorActionPreference = "Stop"

Write-Host "Enabling Windows features required for WSL2..."
dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart
dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart

Write-Host "Setting WSL2 as default..."
wsl --set-default-version 2

Write-Host "Installing Ubuntu..."
wsl --install -d Ubuntu

Write-Host ""
Write-Host "WSL/Ubuntu installation command completed."
Write-Host "If Windows asks for a restart, restart the machine, then open this chat again and ask me to continue Spark/Kafka setup."
Read-Host "Press Enter to close"
