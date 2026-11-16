from modules.common import starter_result
def run(payload):
    topic = str(payload.get("topic", "Unspecified product topic")).strip()
    result = starter_result("Digital product", [
        "Identify a narrow customer problem.",
        "Interview or survey potential buyers.",
        "Create a minimum useful version.",
        "Test willingness to pay before scaling.",
        "Check intellectual-property and marketplace rules."
    ])
    result["topic"] = topic
    result["note"] = "A planning scaffold, not a guarantee of sales."
    return result
