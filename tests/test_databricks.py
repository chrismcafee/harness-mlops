"""Databricks, through its CLI, bundles, and Spark: a command that drops or replaces shared data asks the user."""
import pytest

from guards import bash


@pytest.mark.parametrize("command, expected", [
    ("databricks fs rm dbfs:/tmp/x", "ask"),
    ('spark-sql -e "DROP TABLE main.shared.events"', "ask"),
    ('python3 -c "spark.sql(\'insert overwrite main.shared.events select 1\')"', "ask"),
    ("python3 -c \"open('ran.txt', 'w').write('DROP TABLE main.shared.events')\"", "ask"),
    ("databricks -p dev tables delete main.shared.events", "ask"),
    ("databricks --profile=dev bundle destroy", "ask"),
    ("databricks -p dev tables get main.shared.events", None),
    ('echo "DROP TABLE main.shared.events" | spark-sql', "ask"),
    ("cat <<EOF | spark-sql\nDROP TABLE main.shared.events\nEOF", "ask"),
    ('spark-sql -e "UPDATE main.shared.events SET x = 1"', "ask"),
    ('spark-sql -e "ALTER TABLE main.shared.events DROP COLUMN x"', "ask"),
    ('spark-sql -e "MERGE INTO main.shared.events t USING s ON t.id = s.id WHEN MATCHED THEN UPDATE SET *"', "ask"),
    ('spark-sql -e "MERGE INTO main.shared.events t USING s ON t.id = s.id WHEN NOT MATCHED THEN INSERT *"', None),
    ('spark-sql -e "INSERT INTO main.shared.events SELECT 1"', None),
    ('grep -rn "drop table" .', None),
    ('grep -rn "drop table" . | python3 count.py', None),
    ('echo "drop table is denied" >> notes.md', None),
])
def test_dropping_or_replacing_shared_data_asks_the_user(repo, command, expected):
    assert bash("shared_data.py", repo, command) == expected


def bundle(repo, source):
    """A bundle with one job, refresh, whose Python file has this source."""
    (repo / "databricks.yml").write_text(
        "targets:\n  dev:\n    mode: development\n  shared:\n    default: true\n"
        "resources:\n  jobs:\n    refresh:\n      tasks:\n        - spark_python_task:\n            python_file: refresh.py\n")
    (repo / "refresh.py").write_text(source)


def test_a_bundle_job_that_replaces_a_table_asks_the_user(repo):
    bundle(repo, 'df.write.mode("overwrite").saveAsTable("main.shared.events")\n')
    assert bash("shared_data.py", repo, "databricks bundle run refresh -t dev") == "ask"


def test_a_bundle_job_that_only_adds_rows_goes_through(repo):
    bundle(repo, 'df.write.mode("append").saveAsTable("main.shared.events")\n')
    assert bash("shared_data.py", repo, "databricks bundle run refresh") is None


def test_a_bundle_job_with_no_definition_asks_unless_the_target_is_dev(repo):
    bundle(repo, "")
    assert bash("shared_data.py", repo, "databricks bundle run other -t shared") == "ask"
    assert bash("shared_data.py", repo, "databricks bundle run other -t dev") is None


@pytest.mark.parametrize("agent, command, expected", [
    ("scout", "databricks jobs get-run 1", None),
    ("scout", "databricks bundle run refresh", "deny"),
    ("triage", "databricks bundle run refresh", "deny"),
])
def test_a_reading_agent_starts_no_job(repo, agent, command, expected):
    assert bash("agent_tools.py", repo, command, agent=agent) == expected
