import os
import json
from typing import Dict, Any
from openai import OpenAI

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

def extract_profile_with_llm(text: str) -> Dict[str, Any]:
    system_prompt = """
    You are an information extraction agent for a healthcare insurance recommender.
    Convert the user's free-text description into a JSON object with this schema:

    {
      "ZIP_code": string | null,
      "Age": integer | null,
      "Gender": "Male" | "Female" | null,
      "Pre_existing_conditions": string[],   // list of conditions in lowercase
      "Medication_usage_level": "low" | "medium" | "high" | null,
      "Budget_monthly_USD": integer | null,
      "Metal_pref": "Bronze" | "Silver" | "Gold" | "Platinum" | "Catastrophic" | null,
      "Addons": string[]                     // e.g. ["dental", "vision"]
    }

    - If a value is not explicitly stated, use null (or [] for lists).
    - Do not invent ZIP codes or ages.
    - Output ONLY valid JSON, nothing else.
    """

    user_prompt = f"User: {text}"

    completion = client.chat.completions.create(
        model="gpt-4o-mini",  # or any model you want
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0,
    )

    raw = completion.choices[0].message.content
    data = json.loads(raw)

    # Ensure types + safe defaults
    return {
        "ZIP_code": data.get("ZIP_code"),
        "Age": data.get("Age"),
        "Gender": data.get("Gender"),
        "Pre_existing_conditions": data.get("Pre_existing_conditions") or [],
        "Medication_usage_level": data.get("Medication_usage_level"),
        "Budget_monthly_USD": data.get("Budget_monthly_USD"),
        "Metal_pref": data.get("Metal_pref"),
        "Addons": data.get("Addons") or [],
        "raw_text": text,
    }
