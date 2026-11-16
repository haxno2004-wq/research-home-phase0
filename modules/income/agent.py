from modules.common import starter_result
def run(payload):
    idea = str(payload.get("idea", "Unspecified income idea")).strip()
    result = starter_result("Income workflow", [
        "Define the customer and problem.",
        "Estimate costs, time and realistic revenue assumptions.",
        "Validate demand before spending money.",
        "Record outcomes and review weekly."
    ])
    result["idea"] = idea
    result["note"] = "Planning scaffold only; no earnings are guaranteed."
    return result
