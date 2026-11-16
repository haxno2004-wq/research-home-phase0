from core.database import init_db, upsert_project
from core.registry import get_plugins

def main():
    init_db()
    for plugin in get_plugins():
        upsert_project({
            "id": plugin["id"],
            "name": plugin["name"],
            "description": plugin["description"],
            "status": "starter"
        })
    print("Database initialized and built-in projects registered.")

if __name__ == "__main__":
    main()
