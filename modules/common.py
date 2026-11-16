from datetime import datetime
def starter_result(module, next_steps):
    return {
        "message": module + " starter workflow prepared.",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "next_steps": next_steps
    }
