"""Eğitim scriptleri (pretrain_tr.py, iobor_ft.py) için ortak yardımcılar."""
import os, torch
from transformers import AutoTokenizer, AutoModelForCausalLM, AutoProcessor
import donanim

PROFIL = "auto"
PROFILLER = {
    "gemma": {"sohbet": "google/gemma-4-E2B-it", "taban": "google/gemma-4-E2B"},
    "qwen3b": {"sohbet": "Qwen/Qwen2.5-3B-Instruct", "taban": "Qwen/Qwen2.5-3B"},
}

dev = "cuda" if torch.cuda.is_available() else ("mps" if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available() else "cpu")
torch.set_num_threads(donanim.cekirdek())


def dtype_sec():
    if dev == "cuda":
        return torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    return torch.float16 if dev == "mps" else torch.float32


def profil():
    if PROFIL in PROFILLER:
        return PROFIL
    return "gemma" if dev == "cuda" else "qwen3b"


def modeli_yukle(model_id, tok_id=None):
    tok_id = tok_id or model_id
    tok = AutoTokenizer.from_pretrained(tok_id)
    if not getattr(tok, "chat_template", None):
        try:
            tok.chat_template = AutoProcessor.from_pretrained(tok_id).chat_template
        except Exception:
            pass
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    tok.padding_side = "right"
    model = AutoModelForCausalLM.from_pretrained(model_id, dtype=dtype_sec(), low_cpu_mem_usage=True).to(dev)
    model.config.use_cache = True
    print(f"IOBOR AI motoru hazırlandı | Cihaz: {dev}")
    return tok, model


def lora_ekle(model, r=32):
    from peft import LoraConfig, get_peft_model  # pip install peft
    cfg = LoraConfig(r=r, lora_alpha=r * 2, lora_dropout=0.05, target_modules="all-linear", task_type="CAUSAL_LM")
    model = get_peft_model(model, cfg)
    model.print_trainable_parameters()
    return model
