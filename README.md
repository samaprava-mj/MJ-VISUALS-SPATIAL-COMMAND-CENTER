# MJ VISUALS — Spatial Command Center

Official repository for the MJ VISUALS Spatial Command Center.

## Current source snapshot
The latest source available in the project files is V4.3 with the Ollama integration update. This repository is being initialized with safe project metadata first; the full application source still needs to be committed from the user's local project folder.

## Local application
- Python / Flask dashboard
- Spatial dark UI
- AI provider configuration (OpenAI or local Ollama)
- Content tasks and integration status
- Local-only computer assistant controls

## Run locally
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000.

## Security
Do not commit `.env`, API keys, local data, logs, or virtual environments. The current application is designed for local use and has no user authentication. Do not expose it directly to the public internet until authentication and cloud-safe computer-control protections are implemented. Local Ollama is not automatically reachable from a cloud host.
