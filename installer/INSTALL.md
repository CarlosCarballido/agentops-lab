# AgentOps Lab for Windows

Use Windows 10 version 1809 or later, or Windows 11, on a 64-bit PC with Microsoft Edge WebView2 Evergreen Runtime. Full mode also requires a Windows version supported by your Docker Desktop installation, Docker Compose v2 with Linux containers, and Ollama listening locally on port 11434.

## Install

1. Download the installer and SHA256SUMS.txt from the same GitHub Release. Run `Get-FileHash .\AgentOps-Lab-Setup-v1.1.0.exe -Algorithm SHA256` in PowerShell and match the hexadecimal digest before running the installer.
2. Select your language, installation folder and components. Demo mode is included. Select Full mode if you intend to use Docker and Ollama. The installer uses your Windows account and offers Start menu and desktop shortcuts.
3. If prompted for WebView2, install Microsoft's Evergreen Runtime, then reopen Setup. The installer is unsigned and Windows SmartScreen may show a publisher warning.
4. Launch AgentOps Lab and select a mode. For the portable edition, extract the complete ZIP first and run AgentOps-Lab.exe inside the extracted folder.

## Use the demo offline

Choose a recorded question in English or Spanish, open its policy citations and follow the incident form. Approve or cancel the proposal. The app presents previously recorded Qwen responses and simulates automation through local ticket registration. No Docker, Ollama, model download or GPU is required.

## Run the full stack

Start Docker Desktop and Ollama before opening Full mode. The launcher checks the local Ollama model catalog and starts a dedicated Docker Compose project with FastAPI, Qdrant and n8n. The default generation model is Qwen3 14B and the embedding model is EmbeddingGemma. Allow downloads in the launcher if necessary. Docker may fetch container images on first use. Choose a smaller installed model if resources are limited. A machine with 32 GiB of RAM and approximately 16 GiB of NVIDIA VRAM is recommended for the default model. Leave enough disk space for model weights and Docker images. The API listens on loopback port 18765. Close any application occupying that port before starting Full mode. Closing AgentOps Lab stops its Compose services and preserves their volumes.

Connect a local MCP client to the optional AgentOps-Lab-MCP.exe using stdio while Full mode is running. It exposes the existing read-only document and ticket tools. The desktop and portable editions store SQLite data, WebView2 settings and diagnostic logs under `%LOCALAPPDATA%\AgentOpsLab`. Updates retain those files. In the interactive uninstaller, keep the data or explicitly opt to delete it. Docker volumes and Ollama models stay in their respective installations.

## Known limitations

Recorded questions are a fixed bilingual set. Full mode uses external installations of Docker and Ollama. NVIDIA GPU information is available when nvidia-smi is installed. The portable ZIP uses the same per-user data directory as the installed edition.

## Release verification

In GitHub Actions, a tag push builds and stores the release assets. Download the
installer and ZIP from that run, verify the checksums, and validate those exact
files before using the workflow's manual publication step with the tag and run ID.

Use clean Windows 10 and 11 x64 environments where available. Exercise the
installer, Start menu and desktop shortcuts, both application languages, offline
recorded questions, citations, ticket approval and cancellation. Restart the
app and verify the saved ticket. Test a busy port, absent dependencies, and a
real Full mode run through Qdrant, Qwen and n8n. Check MCP with a local stdio
client. Verify the app's local services stop on exit. Test an in-place update
with existing state when a previous version is available, then uninstall with
both data preferences. Record the OS, artifact hashes and results before release.
