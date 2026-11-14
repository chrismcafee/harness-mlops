"""The assets Dagster refreshes in the released catalog each night."""
import subprocess

import dagster as dg

ASSETS = {"dropout_risk": "dropout", "site_report": "sites", "lab_summary": "labs", "enrollment": "enrollment"}


def refresh(table, job):
    @dg.asset(name=table)
    def run():
        subprocess.run(["python3", "run.py", job], check=True)
    return run


assets = [refresh(table, job) for table, job in ASSETS.items()]
nightly = dg.define_asset_job("nightly")
defs = dg.Definitions(assets=assets, jobs=[nightly], schedules=[dg.ScheduleDefinition(job=nightly, cron_schedule="0 2 * * *")])
