"""Grade only saved completions in the existing isolated Node runner."""
import sys, json, re
from pathlib import Path
import baseline

lab = baseline.lab
sys.path.insert(0, str(Path(__file__).resolve().parent / "Q4T-002"))
from cases import tests, TASKS

schedule = lab.TESTS
for folder in sys.argv[1:]:
    d = Path(folder)
    grades = {}
    for name in [*TASKS, "schedule"]:
        lab.TESTS = schedule if name == "schedule" else tests(name)
        text = json.loads((d / (name + ".json")).read_text(encoding="utf8"))["reply"][
            "choices"
        ][0]["message"]["content"]
        fenced = re.fullmatch(
            r"\s*```(?:js|javascript)?\s*\n(.*?)\n```\s*", text, re.DOTALL
        )
        text = (fenced[1] if fenced else text).strip()
        grades[name] = lab.check_code(text)
        print(
            d.name,
            name,
            grades[name]["returncode"],
            grades[name]["output"][-60:],
            flush=True,
        )
    lab.write_json(d / "grades.json", grades)
    if any(r["returncode"] for r in grades.values()):
        sys.exit(1)
