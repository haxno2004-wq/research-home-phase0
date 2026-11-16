from modules.common import starter_result
def run(payload):
    topic = str(payload.get("topic", "Choose a topic")).strip()
    result = starter_result("Faceless content", [
        "Check audience demand and originality.",
        "Write a short script with a clear hook and useful takeaway.",
        "Create or license visuals and audio; check usage rights.",
        "Review factual claims and platform rules before publishing."
    ])
    result["topic"] = topic
    return result
