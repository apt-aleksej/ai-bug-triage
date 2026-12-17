import json
import math
import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai

load_dotenv(override=True)

DB_PATH = Path("data/bugs_embeddings.json")
SAMPLE_DATA_PATH = Path("data/sample_bugs.json")
EMBEDDING_MODEL = "gemini-embedding-001"


def get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set in environment or .env file.")
    return genai.Client(api_key=api_key)


def get_embedding(text: str) -> list[float]:
    client = get_client()
    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=text,
    )
    return response.embeddings[0].values


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot_product / (norm_a * norm_b)


def load_store() -> list[dict]:
    if DB_PATH.exists():
        return json.loads(DB_PATH.read_text(encoding="utf-8"))
    return []


def save_store(items: list[dict]) -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    DB_PATH.write_text(json.dumps(items, indent=2), encoding="utf-8")


def seed_sample_bugs() -> int:
    """Compute embeddings for sample bugs if the local store is empty."""
    store = load_store()
    if store:
        return len(store)

    if not SAMPLE_DATA_PATH.exists():
        raise FileNotFoundError(f"Sample data not found at {SAMPLE_DATA_PATH}")

    bugs = json.loads(SAMPLE_DATA_PATH.read_text(encoding="utf-8"))
    new_store = []

    for bug in bugs:
        combined_text = (
            f"Title: {bug['title']}\n"
            f"Description: {bug['description']}\n"
            f"Log: {bug.get('log', '')}"
        )
        embedding = get_embedding(combined_text)
        new_store.append(
            {
                "id": bug["id"],
                "title": bug["title"],
                "category": bug["category"],
                "severity": bug["severity"],
                "embedding": embedding,
            }
        )

    save_store(new_store)
    return len(new_store)


def add_bug(
    bug_id: str,
    title: str,
    description: str,
    log: str = "",
    category: str = "Other",
    severity: str = "Medium",
) -> None:
    """Add or update a single bug report in the local vector store."""
    store = load_store()
    combined_text = f"Title: {title}\nDescription: {description}\nLog: {log}"
    embedding = get_embedding(combined_text)

    store = [item for item in store if item["id"] != bug_id]
    store.append(
        {
            "id": bug_id,
            "title": title,
            "category": category,
            "severity": severity,
            "embedding": embedding,
        }
    )
    save_store(store)


def find_similar_bugs(
    description: str, log: str = "", top_k: int = 3
) -> list[dict]:
    """Return top_k most similar bugs with cosine similarity score (0..1)."""
    store = load_store()
    if not store:
        return []

    query_text = f"Description: {description}\nLog: {log}"
    query_vec = get_embedding(query_text)

    scored = []
    for item in store:
        sim = cosine_similarity(query_vec, item["embedding"])
        scored.append(
            {
                "id": item["id"],
                "title": item["title"],
                "category": item["category"],
                "severity": item["severity"],
                "similarity": round(max(0.0, sim), 3),
            }
        )

    scored.sort(key=lambda x: x["similarity"], reverse=True)
    return scored[:top_k]


if __name__ == "__main__":
    count = seed_sample_bugs()
    print(f"Indexed {count} bugs in {DB_PATH}.")

    test_desc = "App logs me out after 35 minutes in background instead of refreshing token."
    test_log = "POST /api/v1/auth/refresh 401 Unauthorized"
    similar = find_similar_bugs(test_desc, test_log, top_k=3)

    print("\nTop matches:")
    for item in similar:
        print(
            f"- {item['id']} ({int(item['similarity'] * 100)}%): "
            f"{item['title']} [{item['category']} | {item['severity']}]"
        )