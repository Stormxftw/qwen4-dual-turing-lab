"""Novel lab prompts, fixed examples and grader. Each value is (arguments, expected)."""
import json

TASKS = {
    "lowerBound": (
        "lowerBound(a, x) returns the first index whose value is >= x in an ascending array of integers, or the length if none. Duplicates allowed. Use O(log n) time.",
        [
            ([[], 0], 0),
            ([[1], 1], 0),
            ([[1, 2, 2, 2, 4], 2], 1),
            ([[-4, -2, 0], -3], 1),
            ([[1, 2], 4], 2),
            ([[0, 0], -1], 0),
            ([[3, 6, 9], 8], 2),
            ([[1, 1, 1], 2], 3),
        ],
    ),
    "unpack": (
        "unpack(s) decodes a string of zero or more groups. Each group is a positive base-10 count (1 through 99, no leading zeros) followed by one lowercase ASCII letter. Repeat each letter by its count. Return null if the entire string does not match the grammar.",
        [
            ([""], ""),
            (["1a2b"], "abb"),
            (["12z"], "z" * 12),
            (["99a1z"], "a" * 99 + "z"),
            (["0b"], None),
            (["01a"], None),
            (["100x"], None),
            (["2b3"], None),
            (["3A"], None),
            (["1a\n"], None),
            (["aa"], None),
            (["2a1a"], "aaa"),
        ],
    ),
    "retryIds": (
        "retryIds(events) takes an array of [id,status] pairs in chronological order. The id is an arbitrary string and status is 'fail' or 'ok'. Return the ids whose last status is 'fail', in order of their FIRST appearance, once each.",
        [
            ([[]], []),
            ([[["a", "fail"]]], ["a"]),
            ([[["a", "fail"], ["a", "ok"]]], []),
            ([[["x", "ok"], ["y", "fail"], ["x", "fail"]]], ["x", "y"]),
            ([[["9", "fail"], ["1", "fail"], ["9", "fail"]]], ["9", "1"]),
            ([[["__proto__", "fail"], ["", "fail"]]], ["__proto__", ""]),
            ([[["a", "ok"], ["b", "ok"]]], []),
            ([[["f", "fail"], ["g", "fail"], ["f", "ok"], ["f", "fail"]]], ["f", "g"]),
        ],
    ),
    "rotate": (
        "rotate(grid) returns a new rectangular matrix rotated 90 degrees clockwise. Input is an array of equal-length rows of integers. Return [] for no rows or zero columns.",
        [
            ([[]], []),
            ([[[], []]], []),
            ([[[1]]], [[1]]),
            ([[[1, 2, 3]]], [[1], [2], [3]]),
            ([[[1], [2]]], [[2, 1]]),
            ([[[1, 2], [3, 4]]], [[3, 1], [4, 2]]),
            ([[[1, 2, 3], [4, 5, 6]]], [[4, 1], [5, 2], [6, 3]]),
            ([[[0, -1], [2, 3], [4, 5]]], [[4, 2, 0], [5, 3, -1]]),
        ],
    ),
    "minCoins": (
        "minCoins(coins, total) returns the fewest coins needed to make the nonnegative integer total exactly, or -1 if impossible. Denominations are positive integers, unsorted, possibly duplicated. Unlimited copies. Use dynamic programming.",
        [
            ([[], 0], 0),
            ([[], 2], -1),
            ([[4, 1, 3], 6], 2),
            ([[2, 4], 3], -1),
            ([[2, 2, 5], 11], 4),
            ([[7], 21], 3),
            ([[3, 7], 0], 0),
            ([[9, 6, 5, 1], 11], 2),
        ],
    ),
}


def prompt(name):
    return (
        "Write one plain JavaScript function. "
        + TASKS[name][0]
        + " Do not mutate inputs. Return only function source without tests, imports, exports, prose or Markdown."
    )


def tests(name):
    return (
        """
import {deepStrictEqual as verifyQ4T} from 'node:assert';
function freezeQ4T(x){if(Array.isArray(x)){x.forEach(freezeQ4T);Object.freeze(x)}}
const casesQ4T="""
        + json.dumps(TASKS[name][1])
        + """;
let hitsQ4T=0;
for(const [args,expected] of casesQ4T){
 freezeQ4T(args);
 try { verifyQ4T("""
        + name
        + """(...args),expected);hitsQ4T++ }
 catch(err){console.error(JSON.stringify(args),err.message)}
}
console.log(hitsQ4T+'/'+casesQ4T.length+' passed');
if(hitsQ4T!==casesQ4T.length)process.exitCode=1;
"""
    )
