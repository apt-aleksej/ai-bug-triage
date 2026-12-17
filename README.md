# 🐞 AI Bug Triage & Duplicate Detection

![Run Tests](https://github.com/apt-aleksej/ai-bug-triage/actions/workflows/tests.yml/badge.svg)

An automated QA & Defect Management tool that analyzes incoming bug reports, proposes root-cause hypotheses and reproduction steps, and detects potential duplicates using semantic vector search.

Built with **Python**, **Google Gemini API (`google-genai`)**, **Pydantic**, **Streamlit**, and pure-Python **cosine similarity**.

## ✨ Key Features
- **Structured Bug Triage:** Converts raw bug descriptions and stack traces into a validated JSON schema (`BugAnalysis`) containing ticket summary, technical category, severity level, rationale, root-cause hypothesis, draft reproduction steps, and suggested owner.
- **Semantic Duplicate Detection:** Generates vector embeddings (`gemini-embedding-001`) and ranks existing tickets using pure-Python cosine similarity (zero heavy C/DLL vector-DB dependencies).
- **Interactive Web UI:** Clean Streamlit interface to submit tickets, review duplicate likelihood badges, and append new tickets directly to the local vector store.
- **Automated Unit Tests:** Fast `pytest` suite covering cosine similarity math, Pydantic schema validation, and mocked duplicate ranking (runs offline without spending API tokens).

<img width="1920" height="887" alt="image" src="https://github.com/user-attachments/assets/0d5efe4e-82fd-4ba8-9733-75e57c316382" />



## 🛠 Tech Stack
- **Language:** Python 3.11+
- **LLM & Embeddings:** Google Gemini API (`gemini-3.5-flash-lite`, `gemini-embedding-001`)
- **Validation:** Pydantic v2
- **UI:** Streamlit
- **Testing:** pytest

## 🚀 Getting Started

1. **Clone the repository**
   ```bash
   git clone https://github.com/apt-aleksej/ai-bug-triage.git
   cd ai-bug-triage
