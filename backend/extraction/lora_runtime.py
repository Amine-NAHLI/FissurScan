"""Optional LoRA/PEFT runtime for note extraction (C5, C8).

Transformers and PEFT stay optional so the API still starts on a PC that only
has Ollama. Imports are guarded because those packages are not in the current
requirements.txt (E1 merges shared deps).
"""

from __future__ import annotations

from typing import Any

from backend.config import EXTRACTION_MODELS_DIR
from backend.extraction.schema import SYSTEM_PROMPT

ADAPTER_WEIGHTS = EXTRACTION_MODELS_DIR / "adapter_model.safetensors"
ADAPTER_CONFIG = EXTRACTION_MODELS_DIR / "adapter_config.json"
BASE_MODEL_ID = "Qwen/Qwen2.5-3B-Instruct"

try:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    PEFT_IMPORT_OK = True
except ImportError:
    torch = None  # type: ignore[assignment]
    PeftModel = None  # type: ignore[assignment]
    AutoModelForCausalLM = None  # type: ignore[assignment]
    AutoTokenizer = None  # type: ignore[assignment]
    PEFT_IMPORT_OK = False

_RUNTIME: dict[str, Any] | None = None


def adapter_ready() -> bool:
    return ADAPTER_WEIGHTS.is_file() and ADAPTER_CONFIG.is_file()


def peft_available() -> bool:
    """PEFT is served only when a GPU can hold the 3B base model."""
    return bool(PEFT_IMPORT_OK and adapter_ready() and _inference_device() == "cuda")


def _inference_device() -> str:
    if torch is None or not torch.cuda.is_available():
        return "cpu"
    total = int(torch.cuda.get_device_properties(0).total_memory)
    # 3B fp16 needs more than a 2-4 Go laptop GPU.
    if total < 6 * 1024 * 1024 * 1024:
        return "cpu"
    return "cuda"


def load_lora_runtime() -> dict[str, Any]:
    """Load the base model + LoRA adapter once (C8)."""
    global _RUNTIME
    if _RUNTIME is not None:
        return _RUNTIME
    if not peft_available() or AutoTokenizer is None or AutoModelForCausalLM is None or PeftModel is None:
        raise RuntimeError(
            "Runtime LoRA indisponible. Installer transformers/peft ou utiliser Ollama."
        )
    device = _inference_device()
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_ID, trust_remote_code=True)
    dtype = torch.float16 if device == "cuda" and torch is not None else torch.float32
    base = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL_ID,
        torch_dtype=dtype,
        trust_remote_code=True,
    )
    model = PeftModel.from_pretrained(base, str(EXTRACTION_MODELS_DIR))
    model.to(device)
    model.eval()
    _RUNTIME = {"tokenizer": tokenizer, "model": model, "device": device}
    return _RUNTIME


def generate_with_lora(note: str, max_new_tokens: int = 180) -> str:
    if torch is None:
        raise RuntimeError("PyTorch est requis pour l'inference LoRA.")
    runtime = load_lora_runtime()
    tokenizer = runtime["tokenizer"]
    model = runtime["model"]
    device = runtime["device"]
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": note},
    ]
    prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )
    inputs = tokenizer(prompt, return_tensors="pt")
    inputs = {key: value.to(device) for key, value in inputs.items()}
    with torch.no_grad():
        output_ids = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
        )
    generated = output_ids[0][inputs["input_ids"].shape[-1] :]
    text = tokenizer.decode(generated, skip_special_tokens=True)
    return str(text).strip()
