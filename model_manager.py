
import requests

OLLAMA_URL = "http://localhost:11434/api/chat"

AVAILABLE_MODELS = {
    "qwen": "qwen2.5:3b",
    "llama": "llama3.2:3b",
    "gemma": "gemma3:1b"
}


def get_available_models():

    response = requests.get(
        "http://localhost:11434/api/tags",
        timeout=30
    )

    response.raise_for_status()

    installed_models = response.json()["models"]

    return [
        model["name"]
        for model in installed_models
    ]


def chat_with_model(model_name, user_message):

    if model_name not in AVAILABLE_MODELS.values():
        raise ValueError("Model is not supported by Nexora AI.")

    payload = {
        "model": model_name,
        "messages": [
            {
                "role": "system",
                "content": "You are Nexora AI, a helpful assistant."
            },
            {
                "role": "user",
                "content": user_message
            }
        ],
        "stream": False
    }

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=180
    )

    response.raise_for_status()

    result = response.json()

    return result["message"]["content"]
