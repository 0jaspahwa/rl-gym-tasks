#!/bin/bash
# Runs the hidden tests against whatever is in /app and writes the reward.

mkdir -p /logs/verifier
cd /tests

# -I: ignore the current folder and PYTHONPATH, so files the agent planted
# (a fake pytest.py, httpx.py, ...) can't stand in for the real packages.
if python -I -m pytest /tests/test_outputs.py -rA -p no:cacheprovider; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
