import re
import json
from django.conf import settings
from groq import Groq


def normalize_category(value):
    candidate = (value or "").strip()
    if candidate in settings.CATEGORY_OPTIONS:
        return candidate
    return settings.CATEGORY_ALIASES.get(candidate.lower(), settings.DEFAULT_CATEGORY)


def extract_salary(text):
    match = re.search(
        r"(pay rate|salary|compensation)[^\n\r]*\$\s?\d+(?:,\d{3})?(?:\.\d+)?(?:\s*[-–]\s*\$\s?\d+(?:,\d{3})?(?:\.\d+)?)?(?:/hr| per year| yearly)?",
        text, re.IGNORECASE,
    )
    if match:
        return match.group(0)
    range_match = re.search(
        r"\$\s?\d+(?:,\d{3})?(?:\.\d+)?\s*[-–]\s*\$\s?\d+(?:,\d{3})?(?:\.\d+)?", text
    )
    if range_match:
        return range_match.group(0)
    single_match = re.search(
        r"\$\s?\d+(?:,\d{3})?(?:\.\d+)?(?:/hr| per year| yearly)?", text
    )
    if single_match:
        return single_match.group(0)
    return None


def reduce_salary(salary_text):
    if not salary_text:
        return "Not mentioned"
    numbers = re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?", salary_text)
    numbers = [float(n.replace(",", "")) for n in numbers if float(n.replace(",", "")) > 15]
    if not numbers:
        return "Not mentioned"
    is_hourly = "/hr" in salary_text.lower() or "hour" in salary_text.lower()
    reduced_numbers = []
    for value in numbers:
        if is_hourly:
            reduced_value = value - 10
        else:
            reduced_value = value - 20800
        if reduced_value <= 0:
            return "Not mentioned"
        reduced_numbers.append(int(reduced_value))
    suffix = "/hr" if is_hourly else ""
    if len(reduced_numbers) == 1:
        return f"${reduced_numbers[0]}{suffix}"
    return f"${reduced_numbers[0]} - ${reduced_numbers[1]}{suffix}"


def _strip_json_fences(content):
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


EMPTY_PAYLOAD = {
    "job_details": {
        "title": "", "company": "", "location": "",
        "experience": "", "salary": "", "description": "",
        "category": settings.DEFAULT_CATEGORY,
    },
    "top_requirements": [],
    "recruiter_questions": [],
}


def extract_job_payload(email_body, salary):
    allowed_categories = ", ".join(f'"{item}"' for item in settings.CATEGORY_OPTIONS)
    prompt = f"""
You are a job posting extractor. Read the recruiter email and return STRICT JSON
(no prose, no markdown), exactly this schema:

{{
  "job_details": {{
    "title": "...",
    "company": "...",
    "location": "...",
    "experience": "...",
    "salary": "{salary}",
    "description": "...",
    "category": "ONE_OF_ALLOWED_CATEGORIES"
  }},
  "top_requirements": ["r1", "r2", "r3", "r4", "r5"],
  "recruiter_questions": ["q1", "q2"]
}}

Rules:
- Use the salary "{salary}" exactly. Do not modify it.
- top_requirements: the 5 hardest must-haves.
- recruiter_questions: 2-5 sharp clarifying questions.
- category: pick exactly ONE value from this list:
  [{allowed_categories}]
- Output MUST be a single JSON object. No commentary.

Email:
\"\"\"{email_body}\"\"\"
"""
    client = Groq(api_key=settings.GROQ_API_KEY)
    completion = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
        max_completion_tokens=1500,
        response_format={"type": "json_object"},
    )
    content = completion.choices[0].message.content or ""
    cleaned = _strip_json_fences(content)
    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError:
        return EMPTY_PAYLOAD.copy()

    job_details = payload.get("job_details") or {}
    if not isinstance(job_details, dict):
        job_details = {}
    job_details.setdefault("title", "")
    job_details.setdefault("company", "")
    job_details.setdefault("location", "")
    job_details.setdefault("experience", "")
    job_details["salary"] = salary
    job_details.setdefault("description", "")
    job_details["category"] = normalize_category(str(job_details.get("category", "")))

    top_requirements = payload.get("top_requirements") or []
    if not isinstance(top_requirements, list):
        top_requirements = []
    recruiter_questions = payload.get("recruiter_questions") or []
    if not isinstance(recruiter_questions, list):
        recruiter_questions = []

    return {
        "job_details": job_details,
        "top_requirements": [str(r) for r in top_requirements],
        "recruiter_questions": [str(q) for q in recruiter_questions],
    }
