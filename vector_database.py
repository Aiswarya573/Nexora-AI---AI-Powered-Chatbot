
import chromadb

# Create a local persistent database
client = chromadb.PersistentClient(
    path="./nexora_vectors"
)

# Create or access a collection
collection = client.get_or_create_collection(
    name="nexora_documents"
)


def store_chunks(chunks, embeddings, document_id):
    """
    Store PDF chunks and their embeddings.
    """

    ids = []
    documents = []
    metadatas = []

    for index, chunk in enumerate(chunks):

        ids.append(f"{document_id}_{index}")

        documents.append(chunk["text"])

        metadatas.append({
            "document_id": str(document_id),
            "page": int(chunk["page"])
        })

    if ids:
        collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas
        )

    print("PDF chunks stored successfully!")


def search_chunks(question_embedding, document_id, top_k=4):
    """
    Search for relevant PDF chunks.
    """

    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=top_k,
        where={
            "document_id": str(document_id)
        }
    )

    return results


def delete_document(document_id):
    """
    Delete vectors belonging to a document.
    """

    collection.delete(
        where={
            "document_id": str(document_id)
        }
    )

    print("Document vectors deleted!")
