import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

GEMINI_MODEL = "gemini-3.5-flash"
MAX_TRANSCRIPT_CHARS = 60000
REQUIRED_KEYS = ["short_summary", "key_points", "technical_terms", "main_lessons"]


def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        return None

    return genai.Client(api_key=api_key)

def summarize_transcript(transcript):
    if not transcript or not transcript.strip():
        return None, "There is no transcript to summarize."

    client = get_gemini_client()
    if client is None:
        return None, "Gemini API key is missing. Check your .env file."

    transcript = transcript[:MAX_TRANSCRIPT_CHARS]

    prompt = (
        "You are a helpful tutor for IT students. "
        "Read the video transcript below and summarize it.\n\n"
        "Return a JSON object with exactly these keys:\n"
        "- short_summary: a string of 3 to 5 sentences.\n"
        "- key_points: a list of 5 to 8 short strings.\n"
        "- technical_terms: a list of objects, each with the keys 'term' and 'meaning'. "
        "Explain each difficult technical term in simple words for a beginner.\n"
        "- main_lessons: a list of 3 to 5 short strings.\n\n"
        "Use simple English. Use only information from the transcript.\n\n"
        "TRANSCRIPT:\n" + transcript
    )

    config = types.GenerateContentConfig(response_mime_type="application/json")

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=config,
        )
        summary = json.loads(response.text)
    except json.JSONDecodeError:
        return None, "The AI gave an unreadable answer. Please try again."
    except Exception:
        return None, "Could not get a summary from the AI. Please try again later."

    if not isinstance(summary, dict) or any(key not in summary for key in REQUIRED_KEYS):
        return None, "The AI answer was incomplete. Please try again."

    return summary, None

if __name__ == "__main__":
    sample = (
        "In this video we learn about variables in Python. "
        "A variable is a name that stores a value. For example, name equals Juan "
        "creates a variable called name. Python is dynamically typed, which means "
        "you do not need to declare the type of a variable. We also talk about "
        "strings, integers, and how to print values using the print function."
    )

    summary, error = summarize_transcript(sample)

    if error:
        print("ERROR:", error)
    else:
        print("SHORT SUMMARY:")
        print(summary["short_summary"])

        print("\nKEY POINTS:")
        for point in summary["key_points"]:
            print("-", point)

        print("\nTECHNICAL TERMS:")
        for item in summary["technical_terms"]:
            print("-", item["term"], ":", item["meaning"])

        print("\nMAIN LESSONS:")
        for lesson in summary["main_lessons"]:
            print("-", lesson)