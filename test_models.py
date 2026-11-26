
from model_manager import (
    get_available_models,
    chat_with_model
)

print("Installed Ollama Models:")

models = get_available_models()

for model in models:
    print("-", model)

print("\nTesting Qwen model...")

answer = chat_with_model(
    "qwen2.5:3b",
    "Explain Python in simple English."
)

print("\nQwen Response:")
print(answer)

print("\nTesting Llama model...")

answer = chat_with_model(
    "llama3.2:3b",
    "Explain SQL in simple English."
)

print("\nLlama Response:")
print(answer)
