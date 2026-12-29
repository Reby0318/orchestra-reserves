#!/bin/bash
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || { python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt; }
for step in score workbook report dashboard audit; do .venv/bin/python $step.py > /tmp/orchestra_$step.log 2>&1 || { echo "$step stopped:"; cat /tmp/orchestra_$step.log; exit 1; }; done
echo "Rebuilt and checked. Opening the dashboard."
open outputs/DASHBOARD.html
