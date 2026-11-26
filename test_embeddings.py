from semantic_search import create_embedding

text = "Python is a programming language."

embedding = create_embedding(text)

print("Embedding created successfully!")
print("Number of values:", len(embedding))
print("First five values:", embedding[:5])