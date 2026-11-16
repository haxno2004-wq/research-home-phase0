# Optional scheduler entry point. Jobs come from each module's manifest.json.
# Keep total work light on an 8 GB machine: sequential jobs, one at a time.
from apscheduler.schedulers.blocking import BlockingScheduler

from core.registry import get_plugins
from core.task_runner import run_project_task


def main():
    scheduler = BlockingScheduler(timezone="Asia/Kolkata")
    registered = []
    for plugin in get_plugins():
        for job in plugin.schedule:
            name = str(job.get("name", "job"))
            cron = str(job.get("cron", "")).strip()
            parts = cron.split()
            if len(parts) != 5:  # only 5-field cron strings are supported
                continue
            minute, hour, day, month, day_of_week = parts
            scheduler.add_job(
                run_project_task,
                trigger="cron", minute=minute, hour=hour, day=day,
                month=month, day_of_week=day_of_week,
                args=[plugin.id, name, {}],
                id=f"{plugin.id}:{name}",
                max_instances=1, coalesce=True, misfire_grace_time=300,
            )
            registered.append(f"{plugin.id}:{name} @ {cron}")
    if not registered:
        print("No scheduled jobs found in modules/*/manifest.json. Nothing to run.")
        return
    for line in registered:
        print("scheduled:", line)
    print("Scheduler running. Press Ctrl+C to stop.")
    scheduler.start()


if __name__ == "__main__":
    main()
