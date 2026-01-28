import faiss
import numpy as np

class VectorStoreManager:
    def __init__(self, dimension=384): # Default dimension for MiniLM
        self.index = faiss.IndexFlatL2(dimension)
        self.id_map = {}

    def add_embedding(self, embedding, metadata):
        vector = np.array([embedding]).astype('float32')
        self.index.add(vector)
        self.id_map[self.index.ntotal - 1] = metadata

    def search(self, query_embedding, k=5):
        vector = np.array([query_embedding]).astype('float32')
        distances, indices = self.index.search(vector, k)
        
        results = []
        for i, idx in enumerate(indices[0]):
            if idx in self.id_map:
                results.append({
                    "metadata": self.id_map[idx],
                    "distance": float(distances[0][i])
                })
        return results
