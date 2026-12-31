# FissurScan LoRA extraction — Colab GPU, seed 42
# Train 300 / val 50. Test 50 only after training.

import json
import random
import re
import subprocess
import sys
import time
from pathlib import Path

START_TS = time.time()

import torch

assert torch.cuda.is_available(), "GPU Colab requis (T4)."
print("GPU:", torch.cuda.get_device_name(0))

subprocess.check_call(
    [
        sys.executable,
        "-m",
        "pip",
        "install",
        "-q",
        "transformers",
        "peft",
        "bitsandbytes",
        "accelerate",
        "datasets",
    ]
)

REPO_URL = "https://github.com/Amine-NAHLI/FissurScan.git"
ROOT = Path("/content/FissurScan")
if not ROOT.exists():
    subprocess.check_call(["git", "clone", "--depth", "1", REPO_URL, str(ROOT)])
subprocess.check_call([sys.executable, str(ROOT / "data/fictif/build_fictif_data.py")])
subprocess.check_call(
    [sys.executable, str(ROOT / "data/fictif/build_fictif_data.py"), "--check"]
)
NOTES = ROOT / "data/fictif/notes_inspection"

SEED = 42
random.seed(SEED)
torch.manual_seed(SEED)
torch.cuda.manual_seed_all(SEED)


def load_jsonl(path: Path):
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


train_rows = load_jsonl(NOTES / "train_300.jsonl")
val_rows = load_jsonl(NOTES / "val_50.jsonl")
test_rows = load_jsonl(NOTES / "test_50.jsonl")
assert len(train_rows) == 300 and len(val_rows) == 50 and len(test_rows) == 50
train_texts = {r["note"].strip().lower() for r in train_rows}
val_texts = {r["note"].strip().lower() for r in val_rows}
test_texts = {r["note"].strip().lower() for r in test_rows}
assert train_texts.isdisjoint(test_texts) and val_texts.isdisjoint(test_texts)
print("splits OK", len(train_rows), len(val_rows), len(test_rows))

from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig

MODEL_ID = "Qwen/Qwen2.5-3B-Instruct"
SYSTEM = (
    "Tu extrais une note d inspection beton en JSON strict. "
    "Cles: ouvrage, zone, largeur_declaree, evolution, missing. "
    "largeur_declaree est une valeur declaree, jamais une mesure certifiee. "
    "Si un champ manque, mets null et ajoute son nom dans missing. "
    "Reponds uniquement avec le JSON."
)

bnb = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.float16,
    bnb_4bit_use_double_quant=True,
)
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, use_fast=True)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token
tokenizer.padding_side = "right"

model = AutoModelForCausalLM.from_pretrained(
    MODEL_ID,
    quantization_config=bnb,
    device_map="auto",
)
model.config.use_cache = False
print("modele charge", MODEL_ID)

FIELDS = ["ouvrage", "zone", "largeur_declaree", "evolution"]
FEWSHOT = train_rows[:4]


def messages_for(note, expected=None, fewshot=False):
    msgs = [{"role": "system", "content": SYSTEM}]
    if fewshot:
        for ex in FEWSHOT:
            msgs.append({"role": "user", "content": ex["note"]})
            msgs.append(
                {
                    "role": "assistant",
                    "content": json.dumps(ex["expected_json"], ensure_ascii=False),
                }
            )
    msgs.append({"role": "user", "content": note})
    if expected is not None:
        msgs.append(
            {"role": "assistant", "content": json.dumps(expected, ensure_ascii=False)}
        )
    return msgs


def extract_json(text):
    text = text.strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    m = re.search(r"\{.*\}", text, flags=re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def normalize(v):
    if v is None:
        return None
    return re.sub(r"\s+", " ", str(v).strip().lower())


@torch.inference_mode()
def predict_note(note, fewshot=False, max_new_tokens=160):
    prompt = tokenizer.apply_chat_template(
        messages_for(note, fewshot=fewshot),
        tokenize=False,
        add_generation_prompt=True,
    )
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    out = model.generate(
        **inputs,
        max_new_tokens=max_new_tokens,
        do_sample=False,
        pad_token_id=tokenizer.pad_token_id,
    )
    gen = tokenizer.decode(
        out[0][inputs["input_ids"].shape[1] :], skip_special_tokens=True
    )
    return gen, extract_json(gen)


def evaluate(rows, fewshot=False, title="eval"):
    n = len(rows)
    valid = 0
    field_ok = {k: 0 for k in FIELDS}
    errors = []
    for row in rows:
        raw, pred = predict_note(row["note"], fewshot=fewshot)
        gold = row["expected_json"]
        ok_schema = isinstance(pred, dict) and all(k in pred for k in FIELDS + ["missing"])
        if ok_schema:
            valid += 1
            for k in FIELDS:
                if normalize(pred.get(k)) == normalize(gold.get(k)):
                    field_ok[k] += 1
        else:
            errors.append({"id": row["id"], "note": row["note"], "raw": raw[:400]})
            continue
        if any(normalize(pred.get(k)) != normalize(gold.get(k)) for k in FIELDS) and len(
            errors
        ) < 8:
            errors.append({"id": row["id"], "gold": gold, "pred": pred})
    report = {
        "title": title,
        "n": n,
        "json_valid_rate": round(valid / n, 4),
        "field_exact": {k: round(field_ok[k] / n, 4) for k in FIELDS},
        "errors_sample": errors[:4],
    }
    print(
        json.dumps(
            {k: report[k] for k in ["title", "n", "json_valid_rate", "field_exact"]},
            ensure_ascii=False,
            indent=2,
        )
    )
    return report


print("Baseline few-shot sur 50 tests — avant LoRA")
baseline_report = evaluate(test_rows, fewshot=True, title="fewshot_before")

from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

model = prepare_model_for_kbit_training(model)
lora = LoraConfig(
    r=8,
    lora_alpha=16,
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
)
model = get_peft_model(model, lora)
model.print_trainable_parameters()

from datasets import Dataset

MAX_LEN = 512


def encode_row(row):
    prompt_msgs = messages_for(row["note"], expected=None, fewshot=False)
    full_msgs = messages_for(row["note"], expected=row["expected_json"], fewshot=False)
    prompt_text = tokenizer.apply_chat_template(
        prompt_msgs, tokenize=False, add_generation_prompt=True
    )
    full_text = tokenizer.apply_chat_template(
        full_msgs, tokenize=False, add_generation_prompt=False
    )
    prompt_ids = tokenizer(prompt_text, add_special_tokens=False)["input_ids"]
    full = tokenizer(
        full_text, add_special_tokens=False, truncation=True, max_length=MAX_LEN
    )
    labels = full["input_ids"][:]
    cut = min(len(prompt_ids), len(labels))
    labels[:cut] = [-100] * cut
    full["labels"] = labels
    return full


train_ds = Dataset.from_list(train_rows).map(
    encode_row, remove_columns=list(train_rows[0].keys())
)
val_ds = Dataset.from_list(val_rows).map(
    encode_row, remove_columns=list(val_rows[0].keys())
)
print(train_ds, val_ds)

from transformers import Trainer, TrainingArguments, DataCollatorForSeq2Seq

OUT_DIR = Path("/content/lora_extraction")
OUT_DIR.mkdir(parents=True, exist_ok=True)

args = TrainingArguments(
    output_dir=str(OUT_DIR / "runs"),
    num_train_epochs=3,
    per_device_train_batch_size=2,
    per_device_eval_batch_size=2,
    gradient_accumulation_steps=4,
    learning_rate=2e-4,
    logging_steps=10,
    eval_strategy="epoch",
    save_strategy="epoch",
    load_best_model_at_end=True,
    metric_for_best_model="eval_loss",
    greater_is_better=False,
    fp16=True,
    seed=SEED,
    data_seed=SEED,
    report_to=[],
    remove_unused_columns=False,
    gradient_checkpointing=True,
)
collator = DataCollatorForSeq2Seq(
    tokenizer=tokenizer, padding=True, label_pad_token_id=-100
)
trainer = Trainer(
    model=model,
    args=args,
    train_dataset=train_ds,
    eval_dataset=val_ds,
    data_collator=collator,
)
train_result = trainer.train()
print(train_result)

model.config.use_cache = True
model.save_pretrained(str(OUT_DIR))
tokenizer.save_pretrained(str(OUT_DIR))
print("adaptateur sauve", OUT_DIR)

print("Eval LoRA sur 50 tests — apres fine-tuning, sans few-shot")
lora_report = evaluate(test_rows, fewshot=False, title="lora_after")
elapsed_min = (time.time() - START_TS) / 60
summary = {
    "seed": SEED,
    "model_id": MODEL_ID,
    "lora_r": 8,
    "epochs": 3,
    "gpu": torch.cuda.get_device_name(0),
    "duration_min": round(elapsed_min, 2),
    "baseline_fewshot": {
        k: baseline_report[k] for k in ["json_valid_rate", "field_exact"]
    },
    "lora": {k: lora_report[k] for k in ["json_valid_rate", "field_exact"]},
    "target_json_valid": 0.95,
}
(OUT_DIR / "eval_summary.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(summary, ensure_ascii=False, indent=2))
print("C2 duree minutes:", summary["duration_min"])
