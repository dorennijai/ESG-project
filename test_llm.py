
from engines.llm_client import (
    get_llm_status,
    generate_response
)

print("Gemini Status:")
print(get_llm_status())

print("\nTesting Gemini API...")

try:
    answer = generate_response(
        "Explain ESG sustainability reporting in three sentences."
    )

    print("\nGemini Response:")
    print(answer)

except Exception as error:
    print("\nGemini API Error:")
    print(error)
