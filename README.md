# Vocal Remover

AI vocal stripping powered by Meta's Demucs htdemucs model.

## First-time setup

Right-click setup.ps1 -> Run with PowerShell

If blocked, open PowerShell and run:
    Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

The script will:
- Create a Python virtual environment
- Install all packages (PyTorch + Demucs, ~2-3 GB)
- Clear stale cache files
- Launch the app automatically

## Usage

1. Click Browse and pick an MP3/WAV/FLAC/M4A file
2. Click REMOVE VOCALS
3. Wait ~1-2 min (first run also downloads the model, ~80 MB)
4. Click Open Output Folder when done

## Output

  htdemucs/
    <song_name>/
      no_vocals.wav   <- instrumentals only
      vocals.wav      <- isolated vocals

## Manual launch (after first setup)

    venv\Scripts\python.exe main.py
