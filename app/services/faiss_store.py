import os
import json
import numpy as np
import faiss
from typing import List, Dict, Tuple
from .llm import get_embeddings


class FaissStore:
    def __init__(self, index_dir: str):
        self.index_dir = index_dir
        os.makedirs(index_dir, exist_ok=True)
        self.index_path = os.path.join(index_dir, "kb.index")
        self.meta_path = os.path.join(index_dir, "kb_meta.jsonl")
        self.dim = 1536  # embedding dim for text-embedding-3-small
        self._index = None

    def _load_index(self):
        if self._index is None:
            if os.path.exists(self.index_path):
                self._index = faiss.read_index(self.index_path)
            else:
                self._index = faiss.IndexFlatIP(self.dim)
        return self._index

    def _save_index(self):
        if self._index is not None:
            faiss.write_index(self._index, self.index_path)

    def add_texts(self, texts: List[str], metadatas: List[Dict]):
        index = self._load_index()
        vectors = get_embeddings(texts)
        vectors = np.array(vectors).astype("float32")
        faiss.normalize_L2(vectors)
        index.add(vectors)
        self._save_index()
        # append metadata
        with open(self.meta_path, "a", encoding="utf-8") as f:
            for m in metadatas:
                f.write(json.dumps(m) + "\n")

    def search(self, query: str, k: int = 5) -> List[Tuple[float, Dict]]:
        index = self._load_index()
        qv = np.array(get_embeddings([query])[0]).astype("float32")[None, :]
        faiss.normalize_L2(qv)
        if index.ntotal == 0:
            return []
        D, I = index.search(qv, min(k, index.ntotal))
        scores = D[0].tolist()
        results = []
        # load meta lines
        if not os.path.exists(self.meta_path):
            return []
        with open(self.meta_path, "r", encoding="utf-8") as f:
            metas = [json.loads(line) for line in f]
        for i, score in zip(I[0], scores):
            if i < len(metas):
                results.append((float(score), metas[i]))
        return results

    def rebuild(self, texts: List[str], metadatas: List[Dict]):
        self._index = faiss.IndexFlatIP(self.dim)
        self.add_texts(texts, metadatas)
