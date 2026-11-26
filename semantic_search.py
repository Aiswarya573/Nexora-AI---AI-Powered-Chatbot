import requests
import numpy as np
import re

OLLAMA_URL = "http://localhost:11434/api/embed"
EMBEDDING_MODEL = "nomic-embed-text"


def create_embedding(text):
    """
    Convert text into a numerical vector using Ollama.
    """

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": EMBEDDING_MODEL,
            "input": text
        },
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    return data["embeddings"][0]


def split_into_chunks(pages, chunk_size=1200, overlap=150):
    """
    Split PDF page text into smaller chunks.
    Keep the original PDF page number.
    """

    chunks = []

    for page_number, page_text in enumerate(pages, start=1):

        if isinstance(page_text, dict):
            page_text = page_text.get("text", "")

        if not page_text:
            continue

        start = 0

        while start < len(page_text):

            end = start + chunk_size

            chunk_text = page_text[start:end].strip()

            if chunk_text:
                chunks.append({
                    "text": chunk_text,
                    "page": page_number
                })

            start += chunk_size - overlap

    return chunks


def cosine_similarity(vector_a, vector_b):
    """
    Calculate similarity between two embedding vectors.
    """

    a = np.array(vector_a, dtype=np.float32)
    b = np.array(vector_b, dtype=np.float32)

    denominator = np.linalg.norm(a) * np.linalg.norm(b)

    if denominator == 0:
        return 0.0

    return float(np.dot(a, b) / denominator)


def retrieve_relevant_chunks(pages, question, top_k=4):
    """
    Find PDF chunks whose meanings are closest to the question.
    """

    if not question.strip():
        return []

    chunks = split_into_chunks(pages)

    if not chunks:
        return []

    # Create an embedding for the user's question.
    question_embedding = create_embedding(question)

    scored_chunks = []

    # Create embeddings for PDF chunks and compare them.
    for chunk in chunks:

        chunk_embedding = create_embedding(chunk["text"])

        score = cosine_similarity(
            question_embedding,
            chunk_embedding
        )

        scored_chunks.append({
            "text": chunk["text"],
            "page": chunk["page"],
            "score": score
        })

    # Highest similarity first.
    scored_chunks.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return scored_chunks[:top_k]


def build_context(results):
    """
    Prepare the retrieved PDF chunks for the AI model.
    """

    if not results:
        return "No relevant information was found in the uploaded PDF."

    context_parts = []

    for item in results:

        context_parts.append(
            f"[PDF Page {item['page']}]\n{item['text']}"
        )

    return "\n\n".join(context_parts)