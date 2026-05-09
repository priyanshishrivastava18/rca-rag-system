from typing import Dict, List

import chromadb


class LogVectorStore:
    def __init__(self, embedding_function, collection_name: str = "logs"):
        self.client = chromadb.EphemeralClient()
        try:
            self.collection = self.client.get_collection(name=collection_name)
        except Exception:
            self.collection = self.client.create_collection(name=collection_name, metadata={"type": "rca_logs"})
        self.embedding_function = embedding_function
        self._ids: List[str] = []
        self._metadata: Dict[str, Dict] = {}

    def add(self, item_id: str, text: str, metadata: Dict):
        embedding = self.embedding_function(text)
        self.collection.add(
            ids=[item_id],
            embeddings=[embedding],
            metadatas=[metadata],
            documents=[text],
        )
        self._ids.append(item_id)
        self._metadata[item_id] = metadata

    def query(self, query_text: str, top_k: int = 5) -> List[Dict]:
        query_embedding = self.embedding_function(query_text)
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=['metadatas', 'distances', 'documents'],
        )
        hits = []
        if results and results.get('ids'):
            ids = results['ids'][0] if 'ids' in results else []
            distances = results.get('distances', [[]])[0]
            metadatas = results.get('metadatas', [[]])[0]
            documents = results.get('documents', [[]])[0]
            for i, (metadata, distance, document) in enumerate(zip(metadatas, distances, documents)):
                item_id = ids[i] if i < len(ids) else f"result-{i}"
                hits.append({
                    'id': item_id,
                    'metadata': metadata,
                    'score': 1.0 - float(distance),
                    'document': document,
                })
        return hits

    def count(self) -> int:
        return len(self._ids)
