"""Run each distinct (task, answer) through the pinned Docker checks once."""
from run import *
from cases import tests

schedule = l.TESTS
cache = {}
for p in sorted(root.glob("*/results.json")):
    d = p.parent
    grades = {}
    for name in [*c.TASKS, "schedule"]:
        text = load(d / (name + ".json"))["reply"]["choices"][0]["message"]["content"]
        key = (name, text)
        if key not in cache:
            l.TESTS = schedule if name == "schedule" else tests(name)
            fenced = re.fullmatch(
                r"\s*```(?:js|javascript)?\s*\n(.*?)\n```\s*", text, re.DOTALL
            )
            result = l.check_code((fenced[1] if fenced else text).strip())
            if result["returncode"] not in (0, 1) or "passed" not in result["output"]:
                raise RuntimeError(result)
            cache[key] = dict(
                **result,
                answer_sha256=hashlib.sha256(text.encode()).hexdigest(),
                tests_sha256=hashlib.sha256(l.TESTS.encode()).hexdigest()
            )
        grades[name] = cache[key]
    save(d / "grades.json", grades)
    print(d.name, [name for name, g in grades.items() if g["returncode"]], flush=True)
print("unique checks", len(cache))
