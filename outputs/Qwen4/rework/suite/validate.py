"""Offline validation of the Qwen4 rework functional suite (no server needed).

Checks, for every task:
  * structure: camelCase name, no collision with the earlier six prompts
  * prompt mentions the exact function name the harness will call, and ends
    with the required "return only source" trailer
  * tests are non-empty, 6-12 cases, JSON-serializable, and JSON round-trip
    cleanly (native JSON types only, no NaN/Infinity/tuples)
  * reference implementation passes ALL its own tests in the Node harness
  * the same reference rewritten as `const name = (args) => { ... }` also
    passes ALL tests (harness accepts top-level const arrow functions)
  * every deliberately broken mutant is valid JS that runs in the harness and
    fails at least one test
"""
import json
import re
import shutil
import sys

from run_suite import grade_source
from tasks import EXISTING_TASK_NAMES, TASKS

EXPECTED_TASK_COUNT = 20
MIN_TESTS = 6
MAX_TESTS = 12
TRAILER = "Return only the function source, without prose, exports, or Markdown fences."
IDENT_RE = re.compile(r"^[a-z][A-Za-z0-9]*$")


def to_arrow(name, reference):
    """Rewrite `function name(params) { ... }` as `const name = (params) => { ... };`."""
    m = re.match(r"^function\s+" + re.escape(name) + r"\s*\(([^)]*)\)\s*\{", reference)
    if not m:
        return None
    params = m.group(1)
    return re.sub(
        r"^function\s+" + re.escape(name) + r"\s*\(" + re.escape(params) + r"\)\s*\{",
        "const %s = (%s) => {" % (name, params),
        reference,
        count=1,
    ) + ";"


def check_test_shape(tests, arity=None):
    problems = []
    if not isinstance(tests, list):
        return ["tests is not a list"]
    if not (MIN_TESTS <= len(tests) <= MAX_TESTS):
        problems.append("test count %d outside %d..%d" % (len(tests), MIN_TESTS, MAX_TESTS))
    for i, case in enumerate(tests):
        if not (isinstance(case, list) and len(case) == 2):
            problems.append("test %d is not a [args, expected] 2-list" % i)
            continue
        if not isinstance(case[0], list):
            problems.append("test %d args is not a list" % i)
            continue
        if arity is not None and len(case[0]) != arity:
            problems.append("test %d passes %d args but signature has %d parameters" % (i, len(case[0]), arity))
    try:
        encoded = json.dumps(tests, allow_nan=False)
    except (TypeError, ValueError) as e:
        problems.append("not JSON-serializable: %s" % e)
        return problems
    try:
        decoded = json.loads(encoded)
    except Exception as e:
        problems.append("JSON decode failed: %s" % e)
        return problems
    if decoded != tests:
        problems.append("JSON round-trip changed tests (non-JSON-native types, e.g. tuples)")
    if not encoded or encoded in ("[]", "null"):
        problems.append("empty serialized tests")
    return problems


def validate(verbose=True):
    node_bin = shutil.which("node")
    header = "Qwen4 rework suite validation (offline, Node harness)"
    print(header)
    print("tasks: %d (expected %d)   node: %s" % (len(TASKS), EXPECTED_TASK_COUNT, node_bin or "NOT FOUND"))
    if node_bin is None:
        print("FAIL: node executable not found on PATH")
        return False

    failures = []
    if len(TASKS) != EXPECTED_TASK_COUNT:
        failures.append("TASKS has %d entries, expected %d" % (len(TASKS), EXPECTED_TASK_COUNT))

    existing = set(EXISTING_TASK_NAMES)
    overlap = [n for n in TASKS if n in existing]
    if overlap:
        failures.append("tasks duplicate earlier prompts: %s" % ", ".join(overlap))

    print("")
    print("%-22s %5s  %-6s %-9s %-9s %-9s %s" % ("task", "tests", "prompt", "reference", "arrow", "mutants", "result"))
    print("%-22s %5s  %-6s %-9s %-9s %-9s %s" % ("-" * 22, "-" * 5, "-" * 6, "-" * 9, "-" * 9, "-" * 9, "-" * 6))

    total_tests = 0
    total_mutants = 0
    tasks_ok = 0
    refs_ok = 0
    arrows_ok = 0
    mutants_rejected = 0

    for key, task in TASKS.items():
        problems = []
        if not isinstance(task, dict):
            failures.append("%s: task entry is not a dict" % key)
            continue
        name = task.get("name")
        if name != key:
            problems.append("entry name %r does not match key %r" % (name, key))
        if not isinstance(name, str) or not IDENT_RE.match(name or ""):
            problems.append("name %r is not camelCase identifier" % (name,))
        if name in existing:
            problems.append("name %r duplicates an earlier prompt" % (name,))
        prompt = task.get("prompt")
        signature = task.get("signature")
        tests = task.get("tests")
        reference = task.get("reference")
        mutants = task.get("mutants")

        # --- prompt checks ------------------------------------------------
        prompt_ok = True
        if not isinstance(prompt, str) or not prompt.strip():
            problems.append("prompt missing or empty")
            prompt_ok = False
        else:
            if not re.search(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"\s*\(", prompt):
                problems.append("prompt does not mention exact function call %s(...)" % name)
                prompt_ok = False
            if not prompt.rstrip().endswith(TRAILER):
                problems.append("prompt does not end with the required trailer")
                prompt_ok = False
        if not isinstance(signature, str) or not re.search(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"\s*\(", signature):
            problems.append("signature missing or does not contain %s(" % name)
            prompt_ok = False

        # --- tests shape / JSON -------------------------------------------
        arity = None
        if isinstance(signature, str):
            m_arity = re.search(r"\(([^)]*)\)", signature)
            if m_arity:
                raw_params = m_arity.group(1).strip()
                arity = 0 if not raw_params else len([p for p in raw_params.split(",") if p.strip()])
        shape_problems = check_test_shape(tests if tests is not None else [], arity=arity)
        problems.extend(shape_problems)
        n_tests = len(tests) if isinstance(tests, list) else 0
        total_tests += n_tests

        # --- reference under Node harness ---------------------------------
        ref_pass = 0
        ref_ok = False
        if not isinstance(reference, str) or not reference.strip():
            problems.append("reference missing or empty")
        elif n_tests:
            res = grade_source(name, reference, tests, node=node_bin)
            ref_pass = res["pass"]
            ref_ok = bool(res["ok"] and res["pass"] == n_tests and not res["failed_tests"] and not res["error"])
            if not ref_ok:
                detail = res["error"] or (res["errors"][0] if res["errors"] else "unknown failure")
                problems.append("reference failed %d/%d tests: %s" % (n_tests - ref_pass, n_tests, detail))

        # --- const arrow form under Node harness --------------------------
        arrow_pass = 0
        arrow_ok = False
        if isinstance(reference, str) and n_tests:
            arrow_src = to_arrow(name, reference)
            if arrow_src is None:
                problems.append("could not rewrite reference as const arrow form")
            else:
                res_a = grade_source(name, arrow_src, tests, node=node_bin)
                arrow_pass = res_a["pass"]
                arrow_ok = bool(res_a["ok"] and res_a["pass"] == n_tests and not res_a["failed_tests"] and not res_a["error"])
                if not arrow_ok:
                    detail = res_a["error"] or (res_a["errors"][0] if res_a["errors"] else "unknown failure")
                    problems.append("const-arrow reference failed %d/%d tests: %s" % (n_tests - arrow_pass, n_tests, detail))

        # --- mutants must run and fail at least one test -------------------
        mut_total = 0
        mut_rejected = 0
        if not isinstance(mutants, list) or len(mutants) == 0:
            problems.append("no deliberately broken mutant provided")
        else:
            mut_total = len(mutants)
            for mi, mutant in enumerate(mutants):
                if not isinstance(mutant, str) or not mutant.strip():
                    problems.append("mutant %d missing or empty" % mi)
                    continue
                res_m = grade_source(name, mutant, tests, node=node_bin)
                if res_m["error"]:
                    problems.append("mutant %d did not run cleanly: %s" % (mi, res_m["error"]))
                elif res_m["pass"] >= n_tests:
                    problems.append("mutant %d passed all %d tests (tests did not catch it)" % (mi, n_tests))
                else:
                    mut_rejected += 1
        total_mutants += mut_total
        mutants_rejected += mut_rejected

        ok = not problems
        if ok:
            tasks_ok += 1
        if ref_ok:
            refs_ok += 1
        if arrow_ok:
            arrows_ok += 1
        for p in problems:
            failures.append("%s: %s" % (key, p))

        print(
            "%-22s %5d  %-6s %-9s %-9s %-9s %s"
            % (
                key,
                n_tests,
                "ok" if prompt_ok else "FAIL",
                "%d/%d" % (ref_pass, n_tests) if n_tests else "n/a",
                "%d/%d" % (arrow_pass, n_tests) if n_tests else "n/a",
                "%d/%d" % (mut_rejected, mut_total) if mut_total else "0/0",
                "PASS" if ok else "FAIL",
            )
        )

    print("")
    if failures:
        print("FAILURES:")
        for f in failures:
            print("  - " + f)
        print("")

    overall = not failures
    if overall:
        print(
            "PASS: %d/%d tasks valid; %d tests serialized (6-12 each); references %d/%d; "
            "const-arrow references %d/%d; mutants rejected %d/%d; every prompt names its function."
            % (
                tasks_ok,
                len(TASKS),
                total_tests,
                refs_ok,
                len(TASKS),
                arrows_ok,
                len(TASKS),
                mutants_rejected,
                total_mutants,
            )
        )
    else:
        print(
            "FAIL: %d problem(s); tasks valid %d/%d; references %d/%d; arrow-form %d/%d; "
            "mutants rejected %d/%d."
            % (len(failures), tasks_ok, len(TASKS), refs_ok, len(TASKS), arrows_ok, len(TASKS), mutants_rejected, total_mutants)
        )
    return overall


def main():
    return 0 if validate() else 1


if __name__ == "__main__":
    sys.exit(main())
