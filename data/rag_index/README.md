# Dossier `data/rag_index/`

Index vectoriel **FAISS** (`index.faiss`, `chunks.jsonl`, `index_meta.json`) généré automatiquement à partir des documents PDF présents dans `data/corpus/pdfs/` avec `intfloat/multilingual-e5-small`.

### Construire / tester / vérifier (portable tout PC)
* Windows : `data\rag_index\build_rag_index.bat` (options : `--check`, `--query "..."`, `--eval-recall`)
* Linux/macOS : `bash data/rag_index/build_rag_index.sh` (options : `--check`, `--query "..."`, `--eval-recall`)
