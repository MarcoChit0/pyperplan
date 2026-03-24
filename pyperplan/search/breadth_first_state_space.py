#
# This file is part of pyperplan.
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>
#

"""
Breadth-first traversal utilities for exporting complete reachable state spaces.
"""

from __future__ import annotations

import csv
import json
from collections import deque
from pathlib import Path

from . import searchspace


def collect_state_space_rows(planning_task):
    """
    Traverse all reachable states with BFS and return one row per state.

    Each row includes:
    - BFS depth
    - plan (sequence of grounded actions) from initial state to this state
    - current state's true facts
    - grounded actions applicable in this state
    """
    queue = deque()
    root = searchspace.make_root_node(planning_task.initial_state)
    queue.append(root)
    closed = {planning_task.initial_state}

    rows = []
    state_id = 0
    while queue:
        node = queue.popleft()
        successors = planning_task.get_successor_states(node.state)
        applicable_actions = sorted(op.name for op, _ in successors)
        plan_actions = [op.name for op in node.extract_solution()]
        rows.append(
            {
                "state_id": state_id,
                "depth": node.g,
                "goal_reached": bool(planning_task.goal_reached(node.state)),
                "plan_actions": plan_actions,
                "state_facts": sorted(node.state),
                "applicable_actions": applicable_actions,
            }
        )
        state_id += 1

        for operator, successor_state in successors:
            if successor_state in closed:
                continue
            queue.append(searchspace.make_child_node(node, operator, successor_state))
            closed.add(successor_state)

    return rows


def write_state_space_csv(rows, csv_path: Path, domain_file: Path, instance_file: Path):
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "domain_file",
        "instance_file",
        "state_id",
        "depth",
        "goal_reached",
        "plan_length",
        "plan_text",
        "plan_json",
        "state_facts_json",
        "applicable_actions_json",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            plan_actions = row["plan_actions"]
            writer.writerow(
                {
                    "domain_file": str(domain_file),
                    "instance_file": str(instance_file),
                    "state_id": row["state_id"],
                    "depth": row["depth"],
                    "goal_reached": str(row["goal_reached"]).lower(),
                    "plan_length": len(plan_actions),
                    "plan_text": "\n".join(plan_actions),
                    "plan_json": json.dumps(plan_actions, ensure_ascii=True),
                    "state_facts_json": json.dumps(row["state_facts"], ensure_ascii=True),
                    "applicable_actions_json": json.dumps(
                        row["applicable_actions"], ensure_ascii=True
                    ),
                }
            )

