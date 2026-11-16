from modules.common import starter_result
def run(payload):
    field = str(payload.get("field", "Computational research")).strip()
    result = starter_result("Academic research SaaS", [
        "Define the research user and recurring pain point.",
        "Map data inputs, permissions and privacy requirements.",
        "Prototype one reproducible workflow.",
        "Validate methods and cite primary sources.",
        "Test with researchers before adding features."
    ])
    result["field"] = field
    return result
