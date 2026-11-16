# Optional scheduler entry point. Keep jobs sequential on an 8 GB machine.
from apscheduler.schedulers.blocking import BlockingScheduler
from core.task_runner import run_project_task

def main():
    scheduler = BlockingScheduler(timezone="Asia/Kolkata")
    # Example: a low-frequency daily health-check task.
    scheduler.add_job(
        lambda: run_project_task("income", "daily-workflow-check", {"mode": "checklist"}),
        trigger="cron", hour=9, minute=0, id="daily-income-check",
        max_instances=1, coalesce=True, misfire_grace_time=300
    )
    print("Scheduler running. Press Ctrl+C to stop.")
    scheduler.start()

if __name__ == "__main__":
    main()
