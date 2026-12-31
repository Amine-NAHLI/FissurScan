# Dossier `models/extraction/`

Adaptateur **LoRA / QLoRA** (**C5**) de `Qwen2.5-3B-Instruct` pour extraire le JSON `{ouvrage, zone, largeur_declaree, evolution}` (**F5**).

Fichiers attendus (hors Git, comme les poids Vision) :

* `adapter_model.safetensors` — SHA256 `614034ebbc594093710b545ffb48df990e8cc7a02d2247a7982504579b150876`
* `adapter_config.json` — SHA256 `4a413e40f36c180a801e75764e86f747631227f5468af23c3c2fceeb03c15d77`
* `eval_summary.json` — SHA256 `cefa65be812ca73b72efa935af6cd48710c41992b354e7c3664772797bd5b213`

Le dossier Drive est public en lecture et son URL figure dans `configs/drive_links.json` (`extraction_adapter.url`). Pour récupérer les fichiers sur un autre PC :

```bat
python scripts/download_from_drive.py --only extraction
```

Fusion locale déjà faite sur ce PC : `models/extraction/merged/`, puis `fissurscan-extract-q4_k_m.gguf`, importé dans Ollama comme `fissurscan-extract`.

```bat
python scripts/download_extraction_base.py
python scripts/merge_lora_extraction.py
ollama create fissurscan-extract -f scripts/Modelfile.extraction
```

Sur le PC de démo, l'inférence produit reste Ollama `qwen2.5:3b` few-shot. Le GPU local a 2 Go, donc PEFT n'est pas servi. Le LoRA GGUF se force avec `FISSURSCAN_EXTRACT_BACKEND=lora_gguf`.
