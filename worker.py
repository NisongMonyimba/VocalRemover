"""
worker.py - uses audioread with FFmpeg to load audio robustly.
"""
import sys, argparse
from pathlib import Path

def log(msg):
    print(msg, flush=True)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    input_path = Path(args.input)
    out_root = Path(args.output)

    # Patch torchaudio.save
    log("Patching torchaudio.save to use soundfile...")
    import soundfile as sf
    import torchaudio as _ta
    def _patched_save(path, src, sample_rate, **kw):
        arr = src.numpy().T
        sf.write(str(path), arr, int(sample_rate), subtype="PCM_16")
    _ta.save = _patched_save
    log("Patch applied.")

    # Load model
    log("Loading htdemucs model...")
    import torch
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    model = get_model("htdemucs")
    model.eval()
    log("Model ready. Stems: " + ", ".join(model.sources))

    # Load audio using audioread (robust chunk accumulation)
    log("Loading audio: " + input_path.name)
    import audioread
    import numpy as np

    chunks = []
    with audioread.audio_open(str(input_path)) as f:
        sr = f.samplerate
        channels = f.channels
        for buf in f:
            # Convert int16 buffer to float32 [-1, 1]
            buf_float = np.frombuffer(buf, dtype=np.int16).astype(np.float32) / 32768.0
            # Reshape to (samples, channels)
            buf_reshaped = buf_float.reshape(-1, channels)
            chunks.append(buf_reshaped)
    # Concatenate all chunks
    audio_data = np.concatenate(chunks, axis=0)
    duration = len(audio_data) / sr
    log(f"Sample rate: {sr} Hz | Duration: {duration:.1f}s | Channels: {channels}")

    # Convert to torch tensor: shape (channels, samples)
    wav = torch.from_numpy(audio_data.T)
    if wav.shape[0] == 1:
        wav = wav.repeat(2, 1)   # make stereo

    # Normalize
    ref = wav.mean(0)
    wav_n = (wav - ref.mean()) / ref.std()

    log("Separating stems (1-2 min on CPU)...")
    with torch.no_grad():
        sources = apply_model(model, wav_n.unsqueeze(0), progress=True, num_workers=0)

    sources = sources * ref.std() + ref.mean()
    sources = sources.squeeze(0)

    names = model.sources
    voc_i = names.index("vocals")
    no_voc_i = [i for i in range(len(names)) if i != voc_i]
    no_vocals = sources[no_voc_i].sum(0)
    vocals = sources[voc_i]

    stem_dir = out_root / "htdemucs" / input_path.stem
    stem_dir.mkdir(parents=True, exist_ok=True)
    nv_path = stem_dir / "no_vocals.wav"
    v_path = stem_dir / "vocals.wav"

    log("Saving no_vocals.wav...")
    _ta.save(str(nv_path), no_vocals, sr)
    log("Saving vocals.wav...")
    _ta.save(str(v_path), vocals, sr)
    print(f"DONE: {nv_path} | {v_path}", flush=True)
    return 0

if __name__ == "__main__":
    sys.exit(main())