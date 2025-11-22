import os
from rank_bm25 import BM25Okapi
from typing import List, Dict


class SimpleRetriever:
    def __init__(self, docs_path: str = "docs"):
        self.docs_path = docs_path
        self.chunks = []
        self.bm25 = None
        self._load_and_index()

    def _load_and_index(self):
        corpus_tokens = []
        if not os.path.exists(self.docs_path): return

        for filename in os.listdir(self.docs_path):
            if not filename.endswith(".md"): continue

            filepath = os.path.join(self.docs_path, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

            # Split by double newline (paragraphs)
            raw_chunks = content.split("\n\n")
            for i, text in enumerate(raw_chunks):
                text = text.strip()
                if not text: continue

                self.chunks.append({
                    "id": f"{filename}::chunk{i}",
                    "content": text,
                    "source": filename
                })
                corpus_tokens.append(text.lower().split())

        if corpus_tokens:
            self.bm25 = BM25Okapi(corpus_tokens)

    def retrieve(self, query: str, top_k: int = 3) -> List[Dict]:
        if not self.bm25: return []

        tokenized_query = query.lower().split()
        scores = self.bm25.get_scores(tokenized_query)

        # Get top indices
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]

        results = []
        for i in top_indices:
            if scores[i] > 0:  # Only return relevant hits
                results.append({**self.chunks[i], "score": float(scores[i])})

        return results