import os
import chromadb
from chromadb.utils import embedding_functions
from sentence_transformers import CrossEncoder

DOCS_DIR   = os.path.join(os.path.dirname(__file__), "..", "data", "knowledge_docs")
CHROMA_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "chroma_db")

def search_query(query, n_results=4):
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )
    client = chromadb.PersistentClient(CHROMA_DIR)
    collection = client.get_collection("sales_knowledge", embedding_function=ef)

    reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

    result = collection.query(query_texts=[query], n_results=20)

    chunks = result["documents"][0]
    sources = result["metadatas"][0]

    pairs = [[query, chunk] for chunk, source in zip(chunks, sources)]

    scores = reranker.predict(pairs)

    combined = list(zip(chunks, sources, scores))
    sorted_combined = sorted(combined, key=lambda x: x[2], reverse=True)
    top4 = sorted_combined[:4]

    output = []
    for chunk, source, score in top4:
        output.append(f"[{source['source']}] {chunk}")
        print(f"Score: {score:.4f} | Source: {source['source']}")

    return output