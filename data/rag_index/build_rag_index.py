"""Build, verify, and query the FissurScan FAISS RAG index (F6-F8, B3.1).

Portable across Windows/Linux/macOS:
  - Uses relative paths from project root (no hardcoded machine paths).
  - Auto-downloads the >= 20 public corpus PDFs if missing (via data/corpus/download_corpus.py).
  - Auto-installs missing RAG dependencies (faiss-cpu, sentence-transformers, pypdf) when needed.
  - Extracts text page-by-page keeping {doc_id, filename, titre, organisme, date, url, licence, page}.
  - Chunks (~200 words, overlap 40 words) & indexes with intfloat/multilingual-e5-small (L2-normalized IP).
  - Supports --check, --query "...", and --eval-recall (against data/eval/rag_recall40.json).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

INDEX_DIR = Path(__file__).resolve().parent
DATA_DIR = INDEX_DIR.parent
CORPUS_DIR = DATA_DIR / "corpus"
PDFS_DIR = CORPUS_DIR / "pdfs"
INVENTORY_CSV = CORPUS_DIR / "corpus_inventory.csv"
CORPUS_DOWNLOADER = CORPUS_DIR / "download_corpus.py"
RECALL40_PATH = DATA_DIR / "eval" / "rag_recall40.json"

FAISS_PATH = INDEX_DIR / "index.faiss"
CHUNKS_PATH = INDEX_DIR / "chunks.jsonl"
META_PATH = INDEX_DIR / "index_meta.json"

DEFAULT_MODEL = "intfloat/multilingual-e5-small"
SEED = 42


def _ensure_package(import_name: str, pip_spec: str, allow_install: bool = True):
    try:
        return __import__(import_name)
    except ImportError:
        if not allow_install:
            raise RuntimeError(f"Package '{pip_spec}' absent (relancez sans --no-install).")
        print(f"[INFO] Package '{pip_spec}' absent — installation automatique...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", pip_spec])
        return __import__(import_name)


def _extract_pdf_pages(pdf_path: Path, allow_install: bool = True) -> list[tuple[int, str]]:
    """Return list of (1-indexed page_number, cleaned_text) using PyMuPDF or pypdf."""
    try:
        import fitz  # type: ignore

        pages: list[tuple[int, str]] = []
        with fitz.open(pdf_path) as doc:
            for idx, page in enumerate(doc, start=1):
                txt = " ".join(page.get_text("text").split())
                if txt:
                    pages.append((idx, txt))
        return pages
    except ImportError:
        pass

    pypdf = _ensure_package("pypdf", "pypdf>=4.0", allow_install=allow_install)
    reader = pypdf.PdfReader(str(pdf_path))
    pages = []
    for idx, page in enumerate(reader.pages, start=1):
        txt = " ".join((page.extract_text() or "").split())
        if txt:
            pages.append((idx, txt))
    return pages


def _chunk_words(text: str, chunk_words: int = 350, overlap_words: int = 60) -> list[str]:
    words = text.split()
    if not words:
        return []
    if len(words) <= chunk_words:
        return [" ".join(words)] if len(" ".join(words)) >= 80 else []
    chunks: list[str] = []
    step = max(1, chunk_words - overlap_words)
    for start in range(0, len(words), step):
        sub = words[start : start + chunk_words]
        joined = " ".join(sub)
        if len(joined) >= 80:
            chunks.append(joined)
        if start + chunk_words >= len(words):
            break
    return chunks


def _load_corpus_metadata() -> dict[str, dict[str, str]]:
    """Load corpus metadata keyed by filename using CORPUS_SOURCES + corpus_inventory.csv."""
    meta_by_titre: dict[str, dict[str, str]] = {}
    if INVENTORY_CSV.is_file():
        with INVENTORY_CSV.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                meta_by_titre[row["titre"].strip()] = row

    ns: dict[str, object] = {"__file__": str(CORPUS_DOWNLOADER), "__name__": "_corpus_meta_loader"}
    exec(compile(CORPUS_DOWNLOADER.read_text(encoding="utf-8"), str(CORPUS_DOWNLOADER), "exec"), ns)
    sources = ns.get("CORPUS_SOURCES", [])
    by_filename: dict[str, dict[str, str]] = {}
    for s in sources:  # type: ignore[attr-defined]
        merged = dict(s)
        if s["titre"] in meta_by_titre:
            merged.update(meta_by_titre[s["titre"]])
        by_filename[s["filename"]] = merged
    return by_filename


def _is_valid_pdf_file(path: Path) -> bool:
    if not path.is_file() or path.stat().st_size < 10_000:
        return False
    try:
        with path.open("rb") as f:
            return f.read(5) == b"%PDF-"
    except OSError:
        return False


def ensure_corpus_pdfs(skip_download: bool = False) -> list[Path]:
    PDFS_DIR.mkdir(parents=True, exist_ok=True)
    pdfs = sorted(p for p in PDFS_DIR.glob("*.pdf") if _is_valid_pdf_file(p))
    if len(pdfs) < 20 and not skip_download:
        print(f"[INFO] Seulement {len(pdfs)} PDFs presents — lancement de download_corpus.py...")
        subprocess.check_call([sys.executable, str(CORPUS_DOWNLOADER)])
        pdfs = sorted(p for p in PDFS_DIR.glob("*.pdf") if _is_valid_pdf_file(p))
    if len(pdfs) < 20:
        raise RuntimeError(f"Corpus insuffisant : {len(pdfs)} PDFs valides (C6 exige >= 20).")
    return pdfs


def build_index(
    model_name: str = DEFAULT_MODEL,
    chunk_words: int = 200,
    overlap_words: int = 40,
    batch_size: int = 32,
    max_pages: int = 60,
    skip_download: bool = False,
    allow_install: bool = True,
) -> dict[str, object]:
    t0 = time.time()
    pdfs = ensure_corpus_pdfs(skip_download=skip_download)
    meta_map = _load_corpus_metadata()

    faiss = _ensure_package("faiss", "faiss-cpu>=1.8.0", allow_install=allow_install)
    st_pkg = _ensure_package("sentence_transformers", "sentence-transformers>=3.0", allow_install=allow_install)
    np = _ensure_package("numpy", "numpy>=1.26", allow_install=allow_install)
    torch = _ensure_package("torch", "torch>=2.2", allow_install=allow_install)

    torch.manual_seed(SEED)
    np.random.seed(SEED)
    if not torch.cuda.is_available():
        torch.set_num_threads(min(8, os.cpu_count() or 4))

    chunks_records: list[dict[str, object]] = []
    docs_indexed = 0

    for pdf_path in pdfs:
        meta = meta_map.get(
            pdf_path.name,
            {
                "titre": pdf_path.stem,
                "organisme": "Inconnu",
                "date": "Inconnue",
                "url": "",
                "licence": "Inconnue",
            },
        )
        doc_id = pdf_path.stem
        pages = _extract_pdf_pages(pdf_path, allow_install=allow_install)
        if max_pages > 0:
            pages = [p for p in pages if p[0] <= max_pages]
        doc_chunks = 0
        for page_num, page_text in pages:
            for part_idx, chunk_txt in enumerate(_chunk_words(page_text, chunk_words, overlap_words)):
                chunks_records.append(
                    {
                        "chunk_id": f"{doc_id}_p{page_num}_c{part_idx}",
                        "doc_id": doc_id,
                        "filename": pdf_path.name,
                        "titre": meta.get("titre", doc_id),
                        "organisme": meta.get("organisme", ""),
                        "date": meta.get("date", ""),
                        "url": meta.get("url", ""),
                        "licence": meta.get("licence", ""),
                        "page": page_num,
                        "text": chunk_txt,
                    }
                )
                doc_chunks += 1
        if doc_chunks > 0:
            docs_indexed += 1
        print(f"  [PDF] {pdf_path.name}: {len(pages)} pages -> {doc_chunks} chunks", flush=True)

    if not chunks_records:
        raise RuntimeError("Aucun chunk extrait du corpus PDF.")

    print(f"[EMB] Encodage de {len(chunks_records)} chunks avec {model_name} ...", flush=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = st_pkg.SentenceTransformer(model_name, device=device)
    model.max_seq_length = 256
    passages = [f"passage: {r['titre']} | {r['text']}" for r in chunks_records]
    embeddings = model.encode(
        passages,
        batch_size=batch_size,
        show_progress_bar=True,
        normalize_embeddings=True,
        convert_to_numpy=True,
    ).astype("float32")

    dim = int(embeddings.shape[1])
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)

    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(FAISS_PATH))
    with CHUNKS_PATH.open("w", encoding="utf-8", newline="\n") as f:
        for rec in chunks_records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    meta_out = {
        "embedding_model": model_name,
        "dimension": dim,
        "num_docs": docs_indexed,
        "num_chunks": len(chunks_records),
        "chunk_words": chunk_words,
        "overlap_words": overlap_words,
        "max_pages_per_doc": max_pages,
        "seed": SEED,
        "elapsed_sec": round(time.time() - t0, 2),
    }
    META_PATH.write_text(json.dumps(meta_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Index FAISS sauvegarde : {FAISS_PATH} ({len(chunks_records)} vecteurs, dim={dim})")
    return meta_out


def verify_index() -> dict[str, object]:
    if not (FAISS_PATH.is_file() and CHUNKS_PATH.is_file() and META_PATH.is_file()):
        raise FileNotFoundError(
            f"Index RAG absent dans {INDEX_DIR}. Lancez build_rag_index.bat (ou python data/rag_index/build_rag_index.py)."
        )
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    with CHUNKS_PATH.open("r", encoding="utf-8") as f:
        chunk_count = sum(1 for line in f if line.strip())
    if chunk_count != int(meta.get("num_chunks", -1)):
        raise AssertionError(f"Incoherence chunks.jsonl ({chunk_count}) vs index_meta.json ({meta.get('num_chunks')})")
    if int(meta.get("num_docs", 0)) < 20:
        raise AssertionError(f"Nombre de documents indexes < 20 : {meta.get('num_docs')}")

    try:
        import faiss  # type: ignore

        idx = faiss.read_index(str(FAISS_PATH))
        if idx.ntotal != chunk_count:
            raise AssertionError(f"Incoherence FAISS ntotal ({idx.ntotal}) vs chunks ({chunk_count})")
    except ImportError:
        pass
    return meta


_STOPWORDS = {
    "les", "des", "une", "pour", "dans", "sur", "avec", "par", "qui", "que",
    "est", "sont", "quel", "quelle", "quels", "quelles", "comment", "pourquoi",
    "plus", "entre", "sous", "cette", "lors", "dont", "the", "and", "for",
}


def _tokenize_terms(text: str) -> list[str]:
    return [
        w
        for w in re.findall(r"[a-z0-9àâäéèêëïîôöùûüç]{3,}", text.lower())
        if w not in _STOPWORDS
    ]


def _hybrid_rank_candidates(
    query: str,
    chunks: list[dict[str, object]],
    dense_scores: object,
    dense_indices: object,
    chunk_toks: list[set[str]],
    idf_map: dict[str, float],
    k: int = 5,
    max_per_doc: int = 1,
) -> list[tuple[int, float]]:
    """Combine FAISS cosine scores with corpus-IDF lexical overlap and per-doc diversity."""
    q_terms = list(dict.fromkeys(_tokenize_terms(query)))
    lex_scores: dict[int, float] = {}
    if q_terms:
        for ci, ts in enumerate(chunk_toks):
            ov = sum(idf_map.get(t, 0.0) for t in q_terms if t in ts)
            if ov > 0:
                lex_scores[ci] = ov
    q_idf_total = sum(idf_map.get(t, 1.0) for t in q_terms)
    lex_norm = max(max(lex_scores.values(), default=0.0), q_idf_total * 0.60, 1e-6)

    cand_dense: dict[int, float] = {}
    for s, ci in zip(dense_scores, dense_indices):
        if int(ci) >= 0:
            cand_dense[int(ci)] = float(s)
    fallback_dense = min(cand_dense.values(), default=0.65)
    # Include top multi-term lexical matches even if dense score fell outside top-N (bilingual/acronym terms)
    for ci, ov in sorted(lex_scores.items(), key=lambda x: -x[1])[:25]:
        if ci not in cand_dense and (ov / lex_norm) >= 0.25:
            cand_dense[ci] = fallback_dense

    ranked = sorted(
        cand_dense.items(),
        key=lambda x: -(0.70 * x[1] + 0.30 * (lex_scores.get(x[0], 0.0) / lex_norm)),
    )

    selected: list[tuple[int, float]] = []
    doc_counts: Counter = Counter()
    for ci, dense_sc in ranked:
        fn = str(chunks[ci]["filename"])
        if doc_counts[fn] >= max_per_doc:
            continue
        doc_counts[fn] += 1
        combined = 0.70 * dense_sc + 0.30 * (lex_scores.get(ci, 0.0) / lex_norm)
        selected.append((ci, round(combined, 4)))
        if len(selected) >= k:
            break
    return selected


def _build_idf(chunks: list[dict[str, object]]) -> tuple[list[set[str]], dict[str, float]]:
    df: Counter = Counter()
    chunk_toks: list[set[str]] = []
    for c in chunks:
        ts = set(_tokenize_terms(f"{c.get('titre', '')} {c.get('text', '')}"))
        chunk_toks.append(ts)
        for t in ts:
            df[t] += 1
    n = max(1, len(chunks))
    idf_map = {t: math.log(1.0 + n / (1.0 + freq)) for t, freq in df.items()}
    return chunk_toks, idf_map


def search_index(query: str, k: int = 5, allow_install: bool = True) -> list[dict[str, object]]:
    verify_index()
    faiss = _ensure_package("faiss", "faiss-cpu>=1.8.0", allow_install=allow_install)
    st_pkg = _ensure_package("sentence_transformers", "sentence-transformers>=3.0", allow_install=allow_install)
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))

    chunks = [json.loads(line) for line in CHUNKS_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    chunk_toks, idf_map = _build_idf(chunks)
    index = faiss.read_index(str(FAISS_PATH))
    model = st_pkg.SentenceTransformer(meta["embedding_model"])
    q_vec = model.encode([f"query: {query}"], normalize_embeddings=True, convert_to_numpy=True).astype("float32")
    scores, indices = index.search(q_vec, 80)
    picked = _hybrid_rank_candidates(query, chunks, scores[0], indices[0], chunk_toks, idf_map, k=k, max_per_doc=1)
    results: list[dict[str, object]] = []
    for ci, score in picked:
        rec = dict(chunks[ci])
        rec["score"] = score
        results.append(rec)
    return results


def eval_recall5(allow_install: bool = True) -> float:
    verify_index()
    if not RECALL40_PATH.is_file():
        raise FileNotFoundError(f"Jeu d'eval absent : {RECALL40_PATH}")
    faiss = _ensure_package("faiss", "faiss-cpu>=1.8.0", allow_install=allow_install)
    st_pkg = _ensure_package("sentence_transformers", "sentence-transformers>=3.0", allow_install=allow_install)
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    chunks = [json.loads(line) for line in CHUNKS_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    chunk_toks, idf_map = _build_idf(chunks)
    index = faiss.read_index(str(FAISS_PATH))
    model = st_pkg.SentenceTransformer(meta["embedding_model"])

    questions = json.loads(RECALL40_PATH.read_text(encoding="utf-8"))["questions"]
    q_texts = [f"query: {q['question']}" for q in questions]
    q_vecs = model.encode(q_texts, normalize_embeddings=True, convert_to_numpy=True).astype("float32")
    scores, indices = index.search(q_vecs, 100)

    hits = 0
    for q, sc_row, idx_row in zip(questions, scores, indices):
        picked = _hybrid_rank_candidates(q["question"], chunks, sc_row, idx_row, chunk_toks, idf_map, k=5, max_per_doc=1)
        expected_docs = set(q["expected_doc_filenames"])
        retrieved_docs = {chunks[ci]["filename"] for ci, _ in picked}
        if expected_docs & retrieved_docs:
            hits += 1
    recall = hits / len(questions)
    print(f"[EVAL] Rappel@5 sur 40 questions : {hits}/{len(questions)} = {recall:.3f} (objectif >= 0.80)")
    return recall


def main() -> int:
    parser = argparse.ArgumentParser(description="Construit et verifie l'index FAISS RAG FissurScan (data/rag_index/).")
    parser.add_argument("--check", action="store_true", help="Verifie uniquement l'index existant.")
    parser.add_argument("--skip-download", action="store_true", help="Ne tente pas de telecharger le corpus si manquant.")
    parser.add_argument("--no-install", action="store_true", help="Desactive l'installation auto des dependances pip.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Modele SentenceTransformer (defaut: {DEFAULT_MODEL}).")
    parser.add_argument("--max-pages", type=int, default=60, help="Pages max par PDF (0 = toutes, defaut: 60).")
    parser.add_argument("--query", type=str, default=None, help="Teste une requete top-5 sur l'index.")
    parser.add_argument("--eval-recall", action="store_true", help="Mesure Rappel@5 sur data/eval/rag_recall40.json.")
    args = parser.parse_args()

    allow_install = not args.no_install

    try:
        if args.check:
            meta = verify_index()
            print(f"[OK] Verification data/rag_index/ reussie : {meta}")
            return 0

        if args.query:
            hits = search_index(args.query, k=5, allow_install=allow_install)
            for i, h in enumerate(hits, 1):
                print(f"[{i}] score={h['score']:.4f} | {h['filename']} p.{h['page']} | {h['titre']}")
                print(f"    {str(h['text'])[:180]}...")
            return 0

        if args.eval_recall:
            recall = eval_recall5(allow_install=allow_install)
            return 0 if recall >= 0.80 else 1

        meta = build_index(
            model_name=args.model,
            max_pages=args.max_pages,
            skip_download=args.skip_download,
            allow_install=allow_install,
        )
        print(f"[OK] Index RAG pret : {meta}")
        return 0
    except (FileNotFoundError, AssertionError, RuntimeError) as exc:
        print(f"[ERREUR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
