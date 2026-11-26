
import chromadb

client = chromadb.PersistentClient(
    path="./test_database"
)

collection = client.get_or_create_collection(
    name="test_collection"
)

# Sample embeddings for testing only
collection.add(
    ids=["1", "2", "3"],
    documents=[
        "Python is a programming language.",
        "SQL manages relational databases.",
        "Power BI creates interactive dashboards."
    ],
    embeddings=[
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0]
    ]
)

results = collection.query(
    query_embeddings=[[0.9, 0.1, 0.0]],
    n_results=2
)

print("Search results:")
print(results["documents"])
