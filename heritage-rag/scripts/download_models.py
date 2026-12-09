"""Download every local model once (about 6 GB). Safe to re-run."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from heritage_rag import config
from huggingface_hub import snapshot_download

for name in [config.EMBED_MODEL, config.RERANK_MODEL, config.NLI_MODEL, config.CLIP_IMAGE_MODEL, config.CLIP_TEXT_MODEL]:
    path = snapshot_download(name, ignore_patterns=["*.onnx", "onnx/*", "openvino/*", "*.h5", "*.ot", "*.msgpack", "tf_model*", "flax_model*", "rust_model*", "imgs/*", "*.jpg", "*.png"])
    print("ok", name, "->", path, flush=True)
try:
    from faster_whisper import WhisperModel
    WhisperModel(config.WHISPER_MODEL, device="cpu", compute_type="int8")
    print("ok whisper", config.WHISPER_MODEL, flush=True)
except Exception as exc:  # optional
    print("whisper skipped:", exc, flush=True)
