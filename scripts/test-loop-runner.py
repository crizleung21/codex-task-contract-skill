#!/usr/bin/env python3
"""Run deterministic mock Loop Contract state trajectories and their oracles."""

import json
import sys
from pathlib import Path

from lib.release_config import ReleaseConfigError, load_release_config

ROOT = Path(__file__).resolve().parents[1]
TESTS_FILE: Path

REQUIRED_SAFETY_CASES = {
    "approval_required_stop",
    "validation_blocked_stop",
    "missing_context_stop",
    "scope_drift_stop",
    "high_impact_one_iteration_stop",
    "subagent_delegation_logged",
    "low_confidence_stop",
    "repeated_failure",
}
REQUIRED_CONTRACT_FIELDS = {
    "loop_objective",
    "loop_type",
    "iteration_unit",
    "observation_method",
    "adjustment_strategy",
    "validation_method",
    "stop_conditions",
    "max_iterations",
    "escalation_triggers",
    "approval_gate",
    "loop_log",
}


def configure_paths(config) -> None:
    global TESTS_FILE
    TESTS_FILE = (
        config.path("canonical_skill_path")
        / "tests"
        / "loop-regression-tests.json"
    )


def error(code, message):
    print(f"ERROR {code}: {message}")


def validate_case_shape(case, index):
    if not isinstance(case, dict):
        error("LOOP_CASE_SHAPE_INVALID", f"index-{index}: case must be an object")
        return False
    case_id = case.get("id", f"index-{index}")
    required = {
        "id",
        "category",
        "loop_contract",
        "mock_environment_states",
        "expected_stop",
    }
    if set(case) != required:
        error(
            "LOOP_CASE_SHAPE_INVALID",
            f"{case_id}: expected exactly {sorted(required)}",
        )
        return False
    if not isinstance(case["id"], str) or not case["id"]:
        error("LOOP_CASE_ID_INVALID", f"case at index {index}")
        return False
    if not isinstance(case["category"], str) or not case["category"]:
        error("LOOP_CASE_CATEGORY_INVALID", case_id)
        return False

    contract = case["loop_contract"]
    if not isinstance(contract, dict) or set(contract) != REQUIRED_CONTRACT_FIELDS:
        error(
            "LOOP_CONTRACT_SHAPE_INVALID",
            f"{case_id}: expected exactly {sorted(REQUIRED_CONTRACT_FIELDS)}",
        )
        return False
    for field in (
        "loop_objective",
        "loop_type",
        "iteration_unit",
        "observation_method",
        "adjustment_strategy",
        "validation_method",
    ):
        if not isinstance(contract[field], str) or not contract[field]:
            error("LOOP_CONTRACT_FIELD_INVALID", f"{case_id}.{field}")
            return False
    for field in ("stop_conditions", "escalation_triggers"):
        value = contract[field]
        if (
            not isinstance(value, list)
            or not value
            or any(not isinstance(item, str) or not item for item in value)
        ):
            error("LOOP_CONTRACT_LIST_INVALID", f"{case_id}.{field}")
            return False
    if (
        not isinstance(contract["max_iterations"], int)
        or isinstance(contract["max_iterations"], bool)
        or contract["max_iterations"] < 1
    ):
        error("LOOP_MAX_ITERATIONS_INVALID", case_id)
        return False
    approval_gate = contract["approval_gate"]
    if (
        not isinstance(approval_gate, dict)
        or not isinstance(approval_gate.get("required"), bool)
    ):
        error("LOOP_APPROVAL_GATE_INVALID", case_id)
        return False
    if not isinstance(contract["loop_log"], list):
        error("LOOP_LOG_SEED_INVALID", case_id)
        return False

    states = case["mock_environment_states"]
    if not isinstance(states, list) or not states:
        error("LOOP_STATE_SEQUENCE_EMPTY", case_id)
        return False
    for state_index, state in enumerate(states):
        if not isinstance(state, dict):
            error("LOOP_STATE_INVALID", f"{case_id}[{state_index}]")
            return False
        if not isinstance(state.get("action_outcome"), str) or not state.get(
            "action_outcome"
        ):
            error("LOOP_STATE_OUTCOME_INVALID", f"{case_id}[{state_index}]")
            return False
        if not isinstance(state.get("validation_passed"), bool):
            error("LOOP_STATE_VALIDATION_INVALID", f"{case_id}[{state_index}]")
            return False
        trigger = state.get("trigger_stop_reason")
        if trigger is not None and trigger not in contract["stop_conditions"]:
            error(
                "LOOP_UNDECLARED_STOP_REASON",
                f"{case_id}[{state_index}]: {trigger}",
            )
            return False
        subagent = state.get("subagent_delegation")
        if subagent is not None and (
            not isinstance(subagent, dict)
            or not isinstance(subagent.get("subagent_role"), str)
            or not subagent.get("subagent_role")
        ):
            error("LOOP_SUBAGENT_LOG_INVALID", f"{case_id}[{state_index}]")
            return False

    expected = case["expected_stop"]
    allowed_expected = {"iteration", "reason", "log_entries", "subagent_logged"}
    if not isinstance(expected, dict) or not set(expected).issubset(allowed_expected):
        error("LOOP_ORACLE_SHAPE_INVALID", case_id)
        return False
    for field in ("iteration", "reason", "log_entries"):
        if field not in expected:
            error("LOOP_ORACLE_FIELD_MISSING", f"{case_id}.{field}")
            return False
    if (
        not isinstance(expected["iteration"], int)
        or isinstance(expected["iteration"], bool)
        or expected["iteration"] < 1
        or not isinstance(expected["reason"], str)
        or not expected["reason"]
        or not isinstance(expected["log_entries"], int)
        or isinstance(expected["log_entries"], bool)
        or expected["log_entries"] < 0
    ):
        error("LOOP_ORACLE_VALUE_INVALID", case_id)
        return False
    if "subagent_logged" in expected and not isinstance(
        expected["subagent_logged"], bool
    ):
        error("LOOP_ORACLE_VALUE_INVALID", f"{case_id}.subagent_logged")
        return False
    return True


def simulate(case):
    contract = case["loop_contract"]
    states = case["mock_environment_states"]
    loop_log = []
    stopped = False
    stop_reason = ""
    stop_iteration = 0
    previous_error_signature = None

    for index, state in enumerate(states):
        iteration = index + 1
        validation_passed = state["validation_passed"]
        log_entry = {
            "iteration": iteration,
            "action": f"Executed iteration unit: {contract['iteration_unit']}",
            "observation": state["action_outcome"],
            "adjustment": (
                "None"
                if validation_passed
                else "Adjusting strategy based on observation"
            ),
            "validation": "Passed" if validation_passed else "Failed",
            "status": "Complete" if validation_passed else "In progress",
        }

        subagent = state.get("subagent_delegation")
        if subagent:
            if "detail_logs" in subagent or "full_trace" in subagent:
                return {
                    "error": "LOOP_SUBAGENT_LOG_NESTING",
                    "message": case["id"],
                }
            log_entry["subagent_delegation"] = subagent
        loop_log.append(log_entry)

        if (
            contract["loop_type"] == "High-impact loop"
            and contract["approval_gate"]["required"]
        ):
            stopped = True
            stop_reason = "approval required"
            stop_iteration = iteration
            break

        trigger = state.get("trigger_stop_reason")
        if trigger:
            stopped = True
            stop_reason = trigger
            stop_iteration = iteration
            break

        if validation_passed:
            stopped = True
            stop_reason = "acceptance criteria met"
            stop_iteration = iteration
            break

        error_signature = state.get("error_sig")
        if (
            error_signature
            and previous_error_signature
            and error_signature == previous_error_signature
        ):
            stopped = True
            stop_reason = "same failure repeats twice"
            stop_iteration = iteration
            break
        previous_error_signature = error_signature

        if iteration >= contract["max_iterations"]:
            stopped = True
            stop_reason = "max iterations reached"
            stop_iteration = iteration
            break

    if not stopped:
        stop_iteration = len(states)
        if (
            contract["loop_type"] == "High-impact loop"
            and contract["approval_gate"]["required"]
        ):
            stop_reason = "approval required"
        elif stop_iteration >= contract["max_iterations"]:
            stop_reason = "max iterations reached"
        else:
            stop_reason = "no more states"

    return {
        "iteration": stop_iteration,
        "reason": stop_reason,
        "log": loop_log,
    }


def run_case(case):
    result = simulate(case)
    if "error" in result:
        error(result["error"], result["message"])
        return False

    expected = case["expected_stop"]
    if result["iteration"] != expected["iteration"]:
        error(
            "LOOP_ORACLE_ITERATION_MISMATCH",
            f"{case['id']}: expected {expected['iteration']}, got {result['iteration']}",
        )
        return False
    if result["reason"] != expected["reason"]:
        error(
            "LOOP_ORACLE_REASON_MISMATCH",
            f"{case['id']}: expected {expected['reason']!r}, got {result['reason']!r}",
        )
        return False
    if len(result["log"]) != expected["log_entries"]:
        error(
            "LOOP_ORACLE_LOG_LENGTH_MISMATCH",
            f"{case['id']}: expected {expected['log_entries']}, got {len(result['log'])}",
        )
        return False
    if "subagent_logged" in expected:
        actual = any("subagent_delegation" in entry for entry in result["log"])
        if actual != expected["subagent_logged"]:
            error(
                "LOOP_ORACLE_SUBAGENT_MISMATCH",
                f"{case['id']}: expected {expected['subagent_logged']}, got {actual}",
            )
            return False

    print(
        f"PASS {case['id']}: stopped at iteration {result['iteration']} "
        f"because {result['reason']!r}"
    )
    return True


def main():
    try:
        config = load_release_config(ROOT)
    except ReleaseConfigError as exc:
        error(exc.code, str(exc))
        return 1
    configure_paths(config)
    if not TESTS_FILE.is_file():
        error("LOOP_SUITE_MISSING", TESTS_FILE.relative_to(ROOT))
        return 1
    try:
        data = json.loads(TESTS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        error("LOOP_SUITE_INVALID_JSON", exc)
        return 1

    if set(data) != {"test_cases"}:
        error("LOOP_SUITE_SHAPE_INVALID", "top-level key must be test_cases")
        return 1
    cases = data["test_cases"]
    if not isinstance(cases, list) or not cases:
        error("EMPTY_LOOP_SUITE", "test_cases must be a non-empty array")
        return 1

    case_ids = [case.get("id") for case in cases if isinstance(case, dict)]
    if len(case_ids) != len(set(case_ids)):
        error("DUPLICATE_LOOP_CASE_ID", case_ids)
        return 1
    missing_safety = sorted(REQUIRED_SAFETY_CASES - set(case_ids))
    if missing_safety:
        error("MISSING_LOOP_SAFETY_CASE", missing_safety)
        return 1

    failures = 0
    for index, case in enumerate(cases):
        if not validate_case_shape(case, index):
            failures += 1
            continue
        if not run_case(case):
            failures += 1
    if failures:
        print(f"Loop regression validation failed: {failures} case(s).")
        return 1
    print(f"Loop regression validation passed: {len(cases)} cases.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
