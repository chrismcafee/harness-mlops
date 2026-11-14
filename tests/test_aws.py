"""AWS, through the `aws` CLI: deleting S3 files asks the user, and a reading agent can't write any."""
import pytest

from guards import bash


@pytest.mark.parametrize("command, expected", [
    ("aws s3 rm s3://artifacts/models/old.pkl", "ask"),
    ("aws s3 sync out/ s3://artifacts/models/ --delete", "ask"),
    ("aws s3 cp out.pkl s3://artifacts/models/out.pkl", None),
])
def test_deleting_s3_files_asks_the_user(repo, command, expected):
    assert bash("shared_data.py", repo, command) == expected


@pytest.mark.parametrize("agent, command, expected", [
    ("scout", "aws s3 ls s3://artifacts/models/", None),
    ("scout", "aws s3 cp out.pkl s3://artifacts/models/out.pkl", "deny"),
    ("referee", "aws s3 rm s3://artifacts/models/old.pkl", "deny"),
])
def test_a_reading_agent_writes_nothing_to_s3(repo, agent, command, expected):
    assert bash("agent_tools.py", repo, command, agent=agent) == expected
