from agent import *
from tempfile import TemporaryDirectory

assert __debug__
fs = {}
apply(fs, "WRITE app.js\na\nb\nc")
assert apply(fs, "READ app.js 2 3")[0] == "2: b\n3: c"
assert apply(fs, "FIND app.js b")[0] == "2: b"
apply(fs, "REPLACE app.js 2 2\nnew")
assert fs["app.js"] == "a\nnew\nc\n"
apply(fs, "PATCH app.js\nnew\n===\nnext")
assert fs["app.js"] == "a\nnext\nc\n"
for raw in [
    "PATCH app.js\nwrong\n===\nno",
    "REPLACE app.js 3 1\nno",
    "WRITE ../app.js\nno",
    "WRITE test.ps1\nno",
]:
    try:
        apply(fs, raw)
    except ValueError as exc:
        if raw.startswith("PATCH"):
            assert "Nearby" in str(exc)
    else:
        raise AssertionError(raw)
assert fs == {"app.js": "a\nnext\nc\n"}
seen = {}
assert [gate(seen, "a") for i in range(3)] == [1, 2, 3]
fs = {k: "demo" for k in core}
passed = {revision(fs)}
assert not ready(fs, passed)
fs["README.md"] = "usage"
assert ready(fs, passed)
fs["app.js"] = "changed"
assert not ready(fs, passed)
print("editing, allowlist, repeat counter and revision checks passed")
if "--browser" in sys.argv:
    from checks import PRIVATE, DEMO

    with TemporaryDirectory(dir=here) as tmp:
        for case in [None, PRIVATE, DEMO]:
            args = [] if case is None else [case]
            r = check(
                {"index.html": "<title>Empty negative control</title>"},
                Path(tmp),
                *args
            )
            assert r["failed"] and not r["errors"], r
            print("Expected failure on blank app", r["failed"][0])
