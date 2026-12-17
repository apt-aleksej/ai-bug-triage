import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.schemas import BugAnalysis

load_dotenv(override=True)

SYSTEM_PROMPT = """You are a senior QA & Defect Management engineer.
Analyze the incoming bug report and optional stack trace/logs.
Be objective, concise, and technical. If logs are missing or incomplete,
state the assumption clearly in root_cause_hypothesis.
"""


def get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set in environment or .env file.")
    return genai.Client(api_key=api_key)


def analyze_bug(description: str, log_snippet: str = "") -> BugAnalysis:
    client = get_client()

    user_content = f"Bug description:\n{description.strip()}"
    if log_snippet and log_snippet.strip():
        user_content += f"\n\nLogs / Stack trace:\n{log_snippet.strip()}"

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=user_content,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=BugAnalysis,
            temperature=0.2,
        ),
    )

    return BugAnalysis.model_validate_json(response.text)


if __name__ == "__main__":
    sample_desc = "Users get HTTP 500 error when trying to export monthly report as PDF."
    sample_log = (
        "Traceback (most recent call last):\n"
        "  File 'reports/exporter.py', line 84, in render_pdf\n"
        "    pdf = weasyprint.HTML(string=html).write_pdf()\n"
        "MemoryError: Unable to allocate 1.4 GiB for PDF buffer"
    )
    result = analyze_bug(sample_desc, sample_log)
    print(result.model_dump_json(indent=2))