import getpass
import os
import sys

from dotenv import load_dotenv
import requests
DEFAULT_MODEL = "gemini-3.5-flash-lite"
API_URL_TEMPLATE = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)
REQUEST_TIMEOUT_SECONDS = 30


def get_api_key() -> str:
    """Return the Gemini API key from environment variables or prompt the user."""
    load_dotenv()
    api_key = (
        os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
    ).strip()
    if api_key:
        return api_key

    print("GEMINI_API_KEY not found in environment or .env file.")
    api_key = getpass.getpass("Enter your Gemini API key: ").strip()
    if not api_key:
        raise ValueError("API key cannot be empty.")
    return api_key


def extract_error_detail(response: requests.Response) -> str:
    """Extract a readable error message from a Gemini API error response."""
    try:
        payload = response.json()
        error = payload.get("error", {})
        message = error.get("message")
        status = error.get("status")
        if message and status:
            return f"{status}: {message}"
        if message:
            return message
    except ValueError:
        pass
    return response.text.strip() or f"HTTP {response.status_code}"


def ask_gemini(api_key: str, question: str, model: str = DEFAULT_MODEL) -> str:
    """Send a question to the Gemini API and return the generated text."""
    url = API_URL_TEMPLATE.format(model=model)
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }
    payload = {
        "contents": [
            {
                "parts": [{"text": question}],
            }
        ]
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=REQUEST_TIMEOUT_SECONDS,
    )

    if not response.ok:
        detail = extract_error_detail(response)
        if response.status_code in (400, 401, 403):
            raise PermissionError(
                f"API key or request rejected ({response.status_code}): {detail}"
            )
        if response.status_code == 429:
            raise RuntimeError(
                f"Rate limit or quota exceeded (429): {detail}"
            )
        raise RuntimeError(
            f"Gemini API error ({response.status_code}): {detail}"
        )

    try:
        data = response.json()
    except ValueError as exc:
        raise RuntimeError("Received invalid JSON from Gemini API.") from exc

    candidates = data.get("candidates") or []
    if not candidates:
        feedback = data.get("promptFeedback", {})
        block_reason = feedback.get("blockReason")
        if block_reason:
            raise RuntimeError(f"Prompt was blocked: {block_reason}")
        raise RuntimeError("No response candidates returned by Gemini API.")

    parts = candidates[0].get("content", {}).get("parts") or []
    text = "".join(part.get("text", "") for part in parts).strip()
    if not text:
        finish_reason = candidates[0].get("finishReason", "UNKNOWN")
        raise RuntimeError(
            f"Empty response text returned (finishReason={finish_reason})."
        )
    return text


def main() -> int:
    """Interactive terminal loop to test a Gemini API key with user questions."""
    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL

    try:
        api_key = get_api_key()
    except (ValueError, KeyboardInterrupt, EOFError) as exc:
        print(f"\nSetup error: {exc}", file=sys.stderr)
        return 1

    print(f"Testing Gemini API with model '{model}'. Type 'exit' or 'quit' to stop.\n")

    while True:
        try:
            question = input("Ask a question: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            return 0

        if not question:
            print("Please enter a non-empty question (or 'exit' to quit).\n")
            continue

        if question.lower() in {"exit", "quit"}:
            print("Goodbye.")
            return 0

        try:
            answer = ask_gemini(api_key, question, model=model)
            print("\nGemini response:")
            print(answer)
            print("-" * 50)
        except PermissionError as exc:
            print(f"\nAuthentication/API key error: {exc}", file=sys.stderr)
            return 1
        except requests.exceptions.Timeout:
            print(
                f"\nNetwork error: Request timed out after {REQUEST_TIMEOUT_SECONDS}s.",
                file=sys.stderr,
            )
        except requests.exceptions.ConnectionError as exc:
            print(f"\nNetwork connection error: {exc}", file=sys.stderr)
        except requests.exceptions.RequestException as exc:
            print(f"\nHTTP request failed: {exc}", file=sys.stderr)
        except RuntimeError as exc:
            print(f"\nAPI error: {exc}", file=sys.stderr)
        except Exception as exc:
            print(f"\nUnexpected error: {exc}", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
