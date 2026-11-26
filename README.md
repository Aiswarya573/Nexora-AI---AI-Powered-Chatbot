# Nexora AI – AI-Powered PDF Chatbot

An AI-powered document question-answering chatbot built using Python and Ollama. Nexora AI allows users to upload PDF documents and interact with their content through natural language questions using Retrieval-Augmented Generation (RAG).

## Project Overview

Nexora AI is designed to make document analysis easier by allowing users to ask questions about uploaded PDF files and receive relevant, context-based answers.

The application integrates a locally running Large Language Model (LLM) through Ollama and uses document processing and semantic retrieval to provide responses based on document content.

## Key Features

- **AI-Powered Chatbot:** Ask questions and receive intelligent responses using an Ollama LLM.
- **PDF Upload and Processing:** Upload PDF documents and extract their text for analysis.
- **Retrieval-Augmented Generation (RAG):** Retrieve relevant document information to support context-aware answers.
- **Semantic Search:** Find relevant information based on the meaning of user queries.
- **Conversation History:** Maintain and manage previous chat conversations.
- **Dataset Analysis:** Upload CSV and Excel datasets and explore their structure and statistics.
- **Data Visualization:** Generate charts to understand dataset patterns.
- **Report Export:** Export analytics reports in PDF and Excel formats.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python, JavaScript |
| AI Model | Ollama |
| LLM | Llama 3.2 |
| AI Architecture | Retrieval-Augmented Generation (RAG) |
| Data Processing | Pandas |
| Backend | Flask |
| Frontend | HTML, CSS, JavaScript |
| Database | SQLite |
| Visualization | Plotly |
| Document Processing | PDF text extraction |

## How It Works

1. The user uploads a PDF document.
2. The application extracts the document text.
3. The document content is processed for retrieval.
4. The user submits a question.
5. The system retrieves relevant information from the document.
6. Ollama generates a response using the retrieved context.
7. The answer is displayed in the chatbot interface.

## Installation and Setup

### Prerequisites

- Python 3.10 or later
- Ollama installed
- Git

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Nexora-AI
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it:

Windows:
```bash
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Download the Ollama Model

```bash
ollama pull llama3.2:3b
```

### 5. Start Ollama

```bash
ollama serve
```

If Ollama is already running in the background, you don't need to start it again.

### 6. Run the Application

```bash
python app.py
```

Open the local application URL displayed in your terminal.

Live Link : [https://nexora-ai-ai-powered-chatbot.onrender.com](https://colors-begins-avon-areas.trycloudflare.com)

## Future Enhancements

- Improve response accuracy and retrieval performance.
- Support additional document formats.
- Add multilingual question answering.
- Introduce advanced AI-powered data analysis.
- Improve chatbot response speed and user experience.
- Add more advanced data visualization capabilities.

## Project Type

Individual Project

## Author

Developed as an individual project to explore Large Language Models, Retrieval-Augmented Generation, document processing, and AI application development.
