"""Fresh 20-task JavaScript functional suite for the Qwen4 Turing rework.

Each task is a pure, deterministic JS function.  Every entry has:

    name       camelCase function name (also the key in TASKS)
    signature  the function signature shown to the model
    prompt     self-contained instruction sent as the single user message
    tests      list of [args, expected], JSON-serializable, 6-12 per task
    reference  known-good JS implementation used only to validate the tests
    mutants    deliberately broken implementations; each must fail >= 1 test

None of these tasks duplicate the earlier six prompts:
lowerBound, unpack, retryIds, rotate, minCoins, schedule.
"""

EXISTING_TASK_NAMES = (
    "lowerBound",
    "unpack",
    "retryIds",
    "rotate",
    "minCoins",
    "schedule",
)

_TRAILER = "Return only the function source, without prose, exports, or Markdown fences."


def _prompt(signature, body):
    return (
        "Implement this function in plain JavaScript:\n\n"
        + signature
        + "\n\n"
        + body
        + "\n\n"
        + _TRAILER
    )


TASKS = {
    # ------------------------------------------------------------------ 1
    "slugify": {
        "name": "slugify",
        "signature": "function slugify(text)",
        "prompt": _prompt(
            "function slugify(text)",
            "Convert text into a URL slug: lowercase all ASCII letters, replace every "
            "maximal run of characters outside a-z and 0-9 with a single hyphen '-', "
            "and remove leading and trailing hyphens. Return \"\" if nothing remains. "
            "Assume text is a string.",
        ),
        "tests": [
            [[""], ""],
            [["  Hello, World!  "], "hello-world"],
            [["already-a-slug"], "already-a-slug"],
            [["A--B"], "a-b"],
            [["--Lead and trail--"], "lead-and-trail"],
            [["C++ & Rust: 101"], "c-rust-101"],
            [["---"], ""],
            [["Qwen4 35B A3B"], "qwen4-35b-a3b"],
            [["ABC"], "abc"],
            [["a_b_c"], "a-b-c"],
        ],
        "reference": r"""function slugify(text) {
  return text.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
}""",
        "mutants": [
            r"""function slugify(text) {
  return text.toLowerCase().replace(/[^a-z0-9]/g, "-").replace(/^-+|-+$/g, "");
}""",
            r"""function slugify(text) {
  return text.toLowerCase().trim().replace(/\s+/g, "-");
}""",
        ],
    },
    # ------------------------------------------------------------------ 2
    "chunk": {
        "name": "chunk",
        "signature": "function chunk(arr, size)",
        "prompt": _prompt(
            "function chunk(arr, size)",
            "Split arr into consecutive chunks of length size; the final chunk may be "
            "shorter. Return [] if arr is empty or if size is not a positive integer. "
            "Do not mutate arr.",
        ),
        "tests": [
            [[[], 3], []],
            [[[1, 2, 3, 4, 5], 2], [[1, 2], [3, 4], [5]]],
            [[[1, 2, 3], 3], [[1, 2, 3]]],
            [[[1, 2], 5], [[1, 2]]],
            [[[1, 2, 3], 0], []],
            [[[1, 2, 3], -2], []],
            [[[1, 2, 3], 1.5], []],
            [[[1, 2, 3], 1], [[1], [2], [3]]],
            [[[0, False, None, "", [1]], 2], [[0, False], [None, ""], [[1]]]],
        ],
        "reference": r"""function chunk(arr, size) {
  if (!Number.isInteger(size) || size <= 0) return [];
  const out = [];
  for (let i = 0; i < arr.length; i += size) out.push(arr.slice(i, i + size));
  return out;
}""",
        "mutants": [
            r"""function chunk(arr, size) {
  if (!Number.isInteger(size) || size <= 0) return [];
  const out = [];
  for (let i = 0; i + size <= arr.length; i += size) out.push(arr.slice(i, i + size));
  return out;
}""",
            r"""function chunk(arr, size) {
  if (size <= 0) return [arr.slice()];
  const out = [];
  for (let i = 0; i < arr.length; i += size) out.push(arr.slice(i, i + size));
  return out;
}""",
        ],
    },
    # ------------------------------------------------------------------ 3
    "flatten": {
        "name": "flatten",
        "signature": "function flatten(arr)",
        "prompt": _prompt(
            "function flatten(arr)",
            "Return a new array with all nested arrays in arr flattened to any depth. "
            "Non-array values are kept in order; empty nested arrays contribute nothing. "
            "Do not mutate arr.",
        ),
        "tests": [
            [[[]], []],
            [[[[]]], []],
            [[[1, [2, [3, [4]]], 5]], [1, 2, 3, 4, 5]],
            [[[[], [1], [[2, 3]], []]], [1, 2, 3]],
            [[[1, 2, 3]], [1, 2, 3]],
            [[["a", [None, [False, 0]], ""]], ["a", None, False, 0, ""]],
            [[[[[1, [2]], 3], [[4]]]], [1, 2, 3, 4]],
            [[[[[[[7]]]]]], [7]],
        ],
        "reference": r"""function flatten(arr) {
  const out = [];
  for (const item of arr) {
    if (Array.isArray(item)) {
      for (const sub of flatten(item)) out.push(sub);
    } else {
      out.push(item);
    }
  }
  return out;
}""",
        "mutants": [
            r"""function flatten(arr) {
  return arr.flat();
}""",
            r"""function flatten(arr) {
  const out = [];
  for (const item of arr) {
    if (Array.isArray(item)) out.push(...flatten(item));
    else if (item) out.push(item);
  }
  return out;
}""",
        ],
    },
    # ------------------------------------------------------------------ 4
    "rot13": {
        "name": "rot13",
        "signature": "function rot13(s)",
        "prompt": _prompt(
            "function rot13(s)",
            "Return a new string where each ASCII letter A-Z or a-z in s is replaced by "
            "the letter 13 positions later in the alphabet, wrapping around and "
            "preserving case. All other characters are unchanged.",
        ),
        "tests": [
            [[""], ""],
            [["Hello, World!"], "Uryyb, Jbeyq!"],
            [["abcXYZ"], "nopKLM"],
            [["ABCDEFGHIJKLMNOPQRSTUVWXYZ"], "NOPQRSTUVWXYZABCDEFGHIJKLM"],
            [["abcdefghijklmnopqrstuvwxyz"], "nopqrstuvwxyzabcdefghijklm"],
            [["123!@#"], "123!@#"],
            [["N n"], "A a"],
            [["Uryyb"], "Hello"],
            [["Why did the chicken cross the road?"], "Jul qvq gur puvpxra pebff gur ebnq?"],
        ],
        "reference": r"""function rot13(s) {
  let out = "";
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    if (c >= 65 && c <= 90) out += String.fromCharCode(((c - 65 + 13) % 26) + 65);
    else if (c >= 97 && c <= 122) out += String.fromCharCode(((c - 97 + 13) % 26) + 97);
    else out += s[i];
  }
  return out;
}""",
        "mutants": [
            r"""function rot13(s) {
  let out = "";
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    if (c >= 97 && c <= 122) out += String.fromCharCode(((c - 97 + 13) % 26) + 97);
    else out += s[i];
  }
  return out;
}""",
            r"""function rot13(s) {
  let out = "";
  for (const ch of s) {
    const c = ch.charCodeAt(0);
    if ((c >= 65 && c <= 90) || (c >= 97 && c <= 122)) {
      const base = c >= 97 ? 97 : 65;
      out += String.fromCharCode(((c - base + 13) % 26) + 97);
    } else {
      out += ch;
    }
  }
  return out;
}""",
        ],
    },
    # ------------------------------------------------------------------ 5
    "countPairs": {
        "name": "countPairs",
        "signature": "function countPairs(nums, target)",
        "prompt": _prompt(
            "function countPairs(nums, target)",
            "Return the number of index pairs (i, j) with i < j such that "
            "nums[i] + nums[j] === target. nums may contain duplicates and negative "
            "integers. Return 0 for an empty array. Do not mutate nums.",
        ),
        "tests": [
            [[[], 0], 0],
            [[[1], 1], 0],
            [[[1, 2, 3], 4], 1],
            [[[1, 1, 1], 2], 3],
            [[[0, 0, 0, 0], 0], 6],
            [[[-2, -1, 0, 1, 2, 3], 1], 3],
            [[[5, 5, 5], 10], 3],
            [[[5, 5, 5], 11], 0],
            [[[1, 2, 3, 4, 5, 6], 7], 3],
            [[[-1, -1, -1], -2], 3],
            [[[1000000, -1000000], 0], 1],
        ],
        "reference": r"""function countPairs(nums, target) {
  let count = 0;
  const seen = new Map();
  for (const x of nums) {
    count += seen.get(target - x) || 0;
    seen.set(x, (seen.get(x) || 0) + 1);
  }
  return count;
}""",
        "mutants": [
            r"""function countPairs(nums, target) {
  let count = 0;
  const seen = new Set();
  for (const x of nums) {
    if (seen.has(target - x)) count++;
    seen.add(x);
  }
  return count;
}""",
            r"""function countPairs(nums, target) {
  let count = 0;
  for (let i = 0; i < nums.length; i++) {
    for (let j = 0; j < nums.length; j++) {
      if (i !== j && nums[i] + nums[j] === target) count++;
    }
  }
  return count;
}""",
        ],
    },
    # ------------------------------------------------------------------ 6
    "gcdList": {
        "name": "gcdList",
        "signature": "function gcdList(nums)",
        "prompt": _prompt(
            "function gcdList(nums)",
            "Return the greatest common divisor of all integers in nums. Treat negative "
            "numbers as their absolute values; the gcd of an empty array or of an "
            "all-zero array is 0. Do not mutate nums.",
        ),
        "tests": [
            [[[]], 0],
            [[[0]], 0],
            [[[0, 0, 0]], 0],
            [[[12, 18]], 6],
            [[[12, 18, 24]], 6],
            [[[7]], 7],
            [[[0, 5]], 5],
            [[[-12, 18]], 6],
            [[[-12, -18]], 6],
            [[[6, 10, 15]], 1],
            [[[1000000007, 2000000014]], 1000000007],
        ],
        "reference": r"""function gcdList(nums) {
  let g = 0;
  for (const n of nums) {
    let a = g;
    let b = Math.abs(n);
    while (b !== 0) {
      const t = a % b;
      a = b;
      b = t;
    }
    g = a;
  }
  return g;
}""",
        "mutants": [
            r"""function gcdList(nums) {
  let g = 0;
  for (const n of nums) {
    let a = g;
    let b = n;
    while (b !== 0) {
      const t = a % b;
      a = b;
      b = t;
    }
    g = a;
  }
  return g;
}""",
            r"""function gcdList(nums) {
  let g = 0;
  for (const n of nums) {
    let a = g;
    let b = Math.abs(n);
    while (b !== 0) {
      const t = a % b;
      a = b;
      b = t;
    }
    g = a;
  }
  return g === 0 ? 1 : g;
}""",
        ],
    },
    # ------------------------------------------------------------------ 7
    "majorityElement": {
        "name": "majorityElement",
        "signature": "function majorityElement(nums)",
        "prompt": _prompt(
            "function majorityElement(nums)",
            "Return the element that appears strictly more than nums.length / 2 times "
            "in nums, or null if no such element exists. Return null for an empty array. "
            "nums may contain negative integers or duplicate values. Do not mutate nums.",
        ),
        "tests": [
            [[[]], None],
            [[[1]], 1],
            [[[2, 2, 1]], 2],
            [[[1, 2, 3]], None],
            [[[1, 2, 1, 2]], None],
            [[[3, 3, 4, 2, 3]], 3],
            [[[-1, -1, 2]], -1],
            [[[0, 0, 0]], 0],
            [[[2, 2, 1, 1, 1, 2, 2]], 2],
            [[[5, 4, 5, 4, 5]], 5],
            [[[7, 7, 7, 1, 2, 3, 4]], None],
        ],
        "reference": r"""function majorityElement(nums) {
  const n = nums.length;
  if (n === 0) return null;
  const counts = new Map();
  for (const x of nums) {
    const c = (counts.get(x) || 0) + 1;
    counts.set(x, c);
    if (c > n / 2) return x;
  }
  return null;
}""",
        "mutants": [
            r"""function majorityElement(nums) {
  if (nums.length === 0) return null;
  const counts = new Map();
  let best = nums[0];
  let bestCount = 0;
  for (const x of nums) {
    const c = (counts.get(x) || 0) + 1;
    counts.set(x, c);
    if (c > bestCount) {
      bestCount = c;
      best = x;
    }
  }
  return best;
}""",
            r"""function majorityElement(nums) {
  const n = nums.length;
  if (n === 0) return null;
  const counts = new Map();
  for (const x of nums) {
    const c = (counts.get(x) || 0) + 1;
    counts.set(x, c);
    if (c >= n / 2) return x;
  }
  return null;
}""",
        ],
    },
    # ------------------------------------------------------------------ 8
    "validBrackets": {
        "name": "validBrackets",
        "signature": "function validBrackets(s)",
        "prompt": _prompt(
            "function validBrackets(s)",
            "Return true if s is a properly nested and balanced sequence of the bracket "
            "characters (), [], and {}, and false otherwise. Any character other than "
            "these six brackets makes the string invalid. The empty string is valid.",
        ),
        "tests": [
            [[""], True],
            [["()"], True],
            [["()[]{}"], True],
            [["(]"], False],
            [["([)]"], False],
            [["{[]}"], True],
            [["("], False],
            [[")("], False],
            [["a"], False],
            [["(())"], True],
            [["{[()()]}"], True],
            [["(()"], False],
        ],
        "reference": r"""function validBrackets(s) {
  const stack = [];
  const pairs = { ")": "(", "]": "[", "}": "{" };
  for (const ch of s) {
    if (ch === "(" || ch === "[" || ch === "{") {
      stack.push(ch);
    } else if (ch === ")" || ch === "]" || ch === "}") {
      if (stack.pop() !== pairs[ch]) return false;
    } else {
      return false;
    }
  }
  return stack.length === 0;
}""",
        "mutants": [
            r"""function validBrackets(s) {
  let a = 0, b = 0, c = 0;
  for (const ch of s) {
    if (ch === "(") a++;
    else if (ch === ")") a--;
    else if (ch === "[") b++;
    else if (ch === "]") b--;
    else if (ch === "{") c++;
    else if (ch === "}") c--;
  }
  return a === 0 && b === 0 && c === 0;
}""",
            r"""function validBrackets(s) {
  const stack = [];
  const pairs = { ")": "(", "]": "[", "}": "{" };
  for (const ch of s) {
    if (ch === "(" || ch === "[" || ch === "{") stack.push(ch);
    else if (ch === ")" || ch === "]" || ch === "}") {
      if (stack.pop() !== pairs[ch]) return false;
    } else return false;
  }
  return true;
}""",
        ],
    },
    # ------------------------------------------------------------------ 9
    "intToRoman": {
        "name": "intToRoman",
        "signature": "function intToRoman(n)",
        "prompt": _prompt(
            "function intToRoman(n)",
            "Convert an integer n from 1 through 3999 to its standard Roman numeral "
            "string using subtractive notation (I, V, X, L, C, D, M; for example "
            "1994 -> \"MCMXCIV\"). Return null for any non-integer or out-of-range input.",
        ),
        "tests": [
            [[1], "I"],
            [[4], "IV"],
            [[9], "IX"],
            [[40], "XL"],
            [[90], "XC"],
            [[1994], "MCMXCIV"],
            [[3999], "MMMCMXCIX"],
            [[3888], "MMMDCCCLXXXVIII"],
            [[0], None],
            [[4000], None],
            [[-5], None],
            [[3.5], None],
        ],
        "reference": r"""function intToRoman(n) {
  if (!Number.isInteger(n) || n < 1 || n > 3999) return null;
  const vals = [1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1];
  const syms = ["M", "CM", "D", "CD", "C", "XC", "L", "XL", "X", "IX", "V", "IV", "I"];
  let out = "";
  for (let i = 0; i < vals.length; i++) {
    while (n >= vals[i]) {
      out += syms[i];
      n -= vals[i];
    }
  }
  return out;
}""",
        "mutants": [
            r"""function intToRoman(n) {
  if (!Number.isInteger(n) || n < 1 || n > 3999) return null;
  const vals = [1000, 500, 100, 50, 10, 5, 1];
  const syms = ["M", "D", "C", "L", "X", "V", "I"];
  let out = "";
  for (let i = 0; i < vals.length; i++) {
    while (n >= vals[i]) {
      out += syms[i];
      n -= vals[i];
    }
  }
  return out;
}""",
            r"""function intToRoman(n) {
  if (n < 1 || n > 3999) return null;
  const vals = [1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1];
  const syms = ["M", "CM", "D", "CD", "C", "XC", "L", "XL", "X", "IX", "V", "IV", "I"];
  let out = "";
  for (let i = 0; i < vals.length; i++) {
    while (n >= vals[i]) {
      out += syms[i];
      n -= vals[i];
    }
  }
  return out;
}""",
        ],
    },
    # ------------------------------------------------------------------ 10
    "evaluateRPN": {
        "name": "evaluateRPN",
        "signature": "function evaluateRPN(tokens)",
        "prompt": _prompt(
            "function evaluateRPN(tokens)",
            "Evaluate an arithmetic expression given in Reverse Polish Notation. tokens "
            "is an array of strings; each token is either an integer literal (optional "
            "leading '-' followed by one or more digits) or one of the operators '+', "
            "'-', '*'. Return the integer result, or null if tokens is empty, contains "
            "an invalid token, has too few operands for an operator, or leaves more "
            "than one value on the stack. Do not mutate tokens.",
        ),
        "tests": [
            [[[]], None],
            [[["7"]], 7],
            [[["2", "1", "+", "3", "*"]], 9],
            [[["4", "13", "5", "+", "*"]], 72],
            [[["3", "4", "-"]], -1],
            [[["-2", "3", "*"]], -6],
            [[["5", "1", "2", "+", "*"]], 15],
            [[["1", "2"]], None],
            [[["+"]], None],
            [[["1", "0", "/"]], None],
            [[["1", "2", "+", "3"]], None],
            [[["a", "b", "+"]], None],
        ],
        "reference": r"""function evaluateRPN(tokens) {
  if (tokens.length === 0) return null;
  const stack = [];
  for (const tok of tokens) {
    if (tok === "+" || tok === "-" || tok === "*") {
      if (stack.length < 2) return null;
      const b = stack.pop();
      const a = stack.pop();
      if (tok === "+") stack.push(a + b);
      else if (tok === "-") stack.push(a - b);
      else stack.push(a * b);
    } else if (typeof tok === "string" && /^-?\d+$/.test(tok)) {
      const v = Number(tok);
      if (!Number.isSafeInteger(v)) return null;
      stack.push(v);
    } else {
      return null;
    }
  }
  return stack.length === 1 ? stack[0] : null;
}""",
        "mutants": [
            r"""function evaluateRPN(tokens) {
  if (tokens.length === 0) return null;
  const stack = [];
  for (const tok of tokens) {
    if (tok === "+" || tok === "-" || tok === "*") {
      if (stack.length < 2) return null;
      const b = stack.pop();
      const a = stack.pop();
      if (tok === "+") stack.push(a + b);
      else if (tok === "-") stack.push(a - b);
      else stack.push(a * b);
    } else if (/^-?\d+$/.test(tok)) {
      stack.push(Number(tok));
    } else {
      return null;
    }
  }
  return stack.length ? stack.pop() : null;
}""",
            r"""function evaluateRPN(tokens) {
  if (tokens.length === 0) return null;
  const stack = [];
  for (const tok of tokens) {
    if (tok === "+" || tok === "-" || tok === "*") {
      if (stack.length < 2) return null;
      const a = stack.pop();
      const b = stack.pop();
      if (tok === "+") stack.push(a + b);
      else if (tok === "-") stack.push(a - b);
      else stack.push(a * b);
    } else if (/^-?\d+$/.test(tok)) {
      stack.push(Number(tok));
    } else {
      return null;
    }
  }
  return stack.length === 1 ? stack[0] : null;
}""",
        ],
    },
    # ------------------------------------------------------------------ 11
    "mergeIntervals": {
        "name": "mergeIntervals",
        "signature": "function mergeIntervals(intervals)",
        "prompt": _prompt(
            "function mergeIntervals(intervals)",
            "Merge an array of [start, end] integer pairs representing closed intervals. "
            "Return a new array of merged intervals sorted by start; intervals that "
            "overlap or touch (next start <= current end) are merged into one. Ignore "
            "any interval with start > end. Do not mutate intervals or its entries.",
        ),
        "tests": [
            [[[]], []],
            [[[[1, 3], [2, 6], [8, 10], [15, 18]]], [[1, 6], [8, 10], [15, 18]]],
            [[[[1, 4], [4, 5]]], [[1, 5]]],
            [[[[5, 6], [1, 2]]], [[1, 2], [5, 6]]],
            [[[[1, 10], [2, 3], [4, 5]]], [[1, 10]]],
            [[[[5, 3]]], []],
            [[[[-5, -2], [-3, 0]]], [[-5, 0]]],
            [[[[1, 1], [1, 1]]], [[1, 1]]],
            [[[[1, 2], [3, 4]]], [[1, 2], [3, 4]]],
            [[[[2, 3], [1, 2], [3, 4], [4, 5]]], [[1, 5]]],
            [[[[0, 0], [-1, 1], [2, 2]]], [[-1, 1], [2, 2]]],
        ],
        "reference": r"""function mergeIntervals(intervals) {
  const valid = [];
  for (const pair of intervals) {
    if (Array.isArray(pair) && pair.length >= 2 && pair[0] <= pair[1]) {
      valid.push([pair[0], pair[1]]);
    }
  }
  valid.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const out = [];
  for (const [s, e] of valid) {
    if (out.length === 0 || s > out[out.length - 1][1]) {
      out.push([s, e]);
    } else if (e > out[out.length - 1][1]) {
      out[out.length - 1][1] = e;
    }
  }
  return out;
}""",
        "mutants": [
            r"""function mergeIntervals(intervals) {
  const valid = [];
  for (const pair of intervals) {
    if (pair[0] <= pair[1]) valid.push([pair[0], pair[1]]);
  }
  valid.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const out = [];
  for (const [s, e] of valid) {
    if (out.length === 0 || s >= out[out.length - 1][1]) out.push([s, e]);
    else if (e > out[out.length - 1][1]) out[out.length - 1][1] = e;
  }
  return out;
}""",
            r"""function mergeIntervals(intervals) {
  intervals.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const out = [];
  for (const [s, e] of intervals) {
    if (s > e) continue;
    if (out.length === 0 || s > out[out.length - 1][1]) out.push([s, e]);
    else if (e > out[out.length - 1][1]) out[out.length - 1][1] = e;
  }
  return out;
}""",
        ],
    },
    # ------------------------------------------------------------------ 12
    "topWords": {
        "name": "topWords",
        "signature": "function topWords(text, k)",
        "prompt": _prompt(
            "function topWords(text, k)",
            "Count the words in text. A word is a maximal run of ASCII letters A-Z or "
            "a-z, compared case-insensitively (use lowercase). Return up to k words as "
            "an array sorted by descending count, breaking ties alphabetically; return "
            "[] if k <= 0 or if there are no words. k is an integer.",
        ),
        "tests": [
            [["", 3], []],
            [["a b c", 0], []],
            [["The cat the CAT sat", 2], ["cat", "the"]],
            [["a a b b c", 2], ["a", "b"]],
            [["one", 5], ["one"]],
            [["Hello, hello! WORLD... world? world", 1], ["world"]],
            [["don't stop", 5], ["don", "stop", "t"]],
            [["B a", 5], ["a", "b"]],
            [["x y z", -1], []],
            [["aa bb aa cc bb aa", 2], ["aa", "bb"]],
            [["Apple apple APPLE banana", 2], ["apple", "banana"]],
        ],
        "reference": r"""function topWords(text, k) {
  if (!Number.isInteger(k) || k <= 0) return [];
  const counts = new Map();
  for (const w of text.match(/[A-Za-z]+/g) || []) {
    const lw = w.toLowerCase();
    counts.set(lw, (counts.get(lw) || 0) + 1);
  }
  return Array.from(counts.entries())
    .sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0))
    .slice(0, k)
    .map((e) => e[0]);
}""",
        "mutants": [
            r"""function topWords(text, k) {
  if (!Number.isInteger(k) || k <= 0) return [];
  const counts = new Map();
  for (const w of text.match(/[A-Za-z]+/g) || []) {
    const lw = w.toLowerCase();
    counts.set(lw, (counts.get(lw) || 0) + 1);
  }
  return Array.from(counts.entries())
    .sort((a, b) => b[1] - a[1])
    .slice(0, k)
    .map((e) => e[0]);
}""",
            r"""function topWords(text, k) {
  if (!Number.isInteger(k) || k <= 0) return [];
  const counts = new Map();
  for (const w of text.match(/[A-Za-z]+/g) || []) {
    counts.set(w, (counts.get(w) || 0) + 1);
  }
  return Array.from(counts.entries())
    .sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0))
    .slice(0, k)
    .map((e) => e[0]);
}""",
        ],
    },
    # ------------------------------------------------------------------ 13
    "maxSubarraySum": {
        "name": "maxSubarraySum",
        "signature": "function maxSubarraySum(nums)",
        "prompt": _prompt(
            "function maxSubarraySum(nums)",
            "Return the maximum sum of a non-empty contiguous subarray of nums (nums "
            "contains integers). Return null if nums is empty. Do not mutate nums.",
        ),
        "tests": [
            [[[]], None],
            [[[-2, -1, -3]], -1],
            [[[-2, 1, -3, 4, -1, 2, 1, -5, 4]], 6],
            [[[5]], 5],
            [[[1, 2, 3]], 6],
            [[[-1, 1]], 1],
            [[[0]], 0],
            [[[-5, 0, -2]], 0],
            [[[2, -1, 2]], 3],
            [[[8, -19, 5, -4, 20]], 21],
            [[[-2, -3, -1, -5]], -1],
        ],
        "reference": r"""function maxSubarraySum(nums) {
  if (nums.length === 0) return null;
  let best = nums[0];
  let cur = nums[0];
  for (let i = 1; i < nums.length; i++) {
    cur = Math.max(nums[i], cur + nums[i]);
    best = Math.max(best, cur);
  }
  return best;
}""",
        "mutants": [
            r"""function maxSubarraySum(nums) {
  if (nums.length === 0) return null;
  let best = 0;
  let cur = 0;
  for (const x of nums) {
    cur = Math.max(0, cur + x);
    best = Math.max(best, cur);
  }
  return best;
}""",
            r"""function maxSubarraySum(nums) {
  if (nums.length === 0) return 0;
  let best = nums[0];
  let cur = nums[0];
  for (let i = 1; i < nums.length; i++) {
    cur = Math.max(nums[i], cur + nums[i]);
    best = Math.max(best, cur);
  }
  return best;
}""",
        ],
    },
    # ------------------------------------------------------------------ 14
    "simplifyPath": {
        "name": "simplifyPath",
        "signature": "function simplifyPath(path)",
        "prompt": _prompt(
            "function simplifyPath(path)",
            "Simplify an absolute Unix-style path string. Components are separated by "
            "one or more '/'; '.' components are ignored; '..' removes the previous "
            "component if one exists (otherwise it stays at root); all other components "
            "are kept literally, including '...'. Return the canonical absolute path "
            "starting with '/', with no trailing slash except for the root itself ('/'). "
            "An empty string returns '/'.",
        ),
        "tests": [
            [[""], "/"],
            [["/"], "/"],
            [["/home/"], "/home"],
            [["/../"], "/"],
            [["/home//foo/"], "/home/foo"],
            [["/a/./b/../../c/"], "/c"],
            [["/a/../../b/../c//.//"], "/c"],
            [["/..."], "/..."],
            [["/a/b/c/../../../.."], "/"],
            [["/a/b/.."], "/a"],
            [["/./././"], "/"],
            [["/foo/bar/../baz/."], "/foo/baz"],
        ],
        "reference": r"""function simplifyPath(path) {
  const stack = [];
  for (const part of path.split("/")) {
    if (part === "" || part === ".") continue;
    if (part === "..") stack.pop();
    else stack.push(part);
  }
  return "/" + stack.join("/");
}""",
        "mutants": [
            r"""function simplifyPath(path) {
  const stack = [];
  for (const part of path.split("/")) {
    if (part === "" || part === "." || part === "...") continue;
    if (part === "..") stack.pop();
    else stack.push(part);
  }
  return "/" + stack.join("/");
}""",
            r"""function simplifyPath(path) {
  const stack = [];
  for (const part of path.split("/")) {
    if (part === ".") continue;
    if (part === "..") stack.pop();
    else stack.push(part);
  }
  return "/" + stack.join("/");
}""",
        ],
    },
    # ------------------------------------------------------------------ 15
    "addBinary": {
        "name": "addBinary",
        "signature": "function addBinary(a, b)",
        "prompt": _prompt(
            "function addBinary(a, b)",
            "Add two nonnegative integers given as binary strings a and b, and return the "
            "sum as a binary string without leading zeros (except return \"0\" for zero). "
            "Each input must be a non-empty string of only '0' and '1' characters; "
            "leading zeros in the inputs are allowed. Return null if either input is "
            "invalid.",
        ),
        "tests": [
            [["0", "0"], "0"],
            [["1", "1"], "10"],
            [["1010", "1011"], "10101"],
            [["1111", "1"], "10000"],
            [["0", "1"], "1"],
            [["101", "11"], "1000"],
            [["001", "01"], "10"],
            [["", "1"], None],
            [["2", "1"], None],
            [["1", "10a"], None],
            [["000", "000"], "0"],
            [["1111111111111111", "1"], "10000000000000000"],
        ],
        "reference": r"""function addBinary(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || !/^[01]+$/.test(a) || !/^[01]+$/.test(b)) {
    return null;
  }
  let i = a.length - 1;
  let j = b.length - 1;
  let carry = 0;
  let out = "";
  while (i >= 0 || j >= 0 || carry) {
    const da = i >= 0 ? a.charCodeAt(i) - 48 : 0;
    const db = j >= 0 ? b.charCodeAt(j) - 48 : 0;
    const sum = da + db + carry;
    out = String(sum % 2) + out;
    carry = sum >= 2 ? 1 : 0;
    i--;
    j--;
  }
  return out.replace(/^0+(?=\d)/, "");
}""",
        "mutants": [
            r"""function addBinary(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || !/^[01]+$/.test(a) || !/^[01]+$/.test(b)) {
    return null;
  }
  let i = a.length - 1;
  let j = b.length - 1;
  let carry = 0;
  let out = "";
  while (i >= 0 || j >= 0 || carry) {
    const da = i >= 0 ? a.charCodeAt(i) - 48 : 0;
    const db = j >= 0 ? b.charCodeAt(j) - 48 : 0;
    const sum = da + db + carry;
    out = String(sum % 2) + out;
    carry = sum >= 2 ? 1 : 0;
    i--;
    j--;
  }
  return out.replace(/^0+/, "");
}""",
            r"""function addBinary(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length === 0 || b.length === 0) {
    return null;
  }
  let i = a.length - 1;
  let j = b.length - 1;
  let carry = 0;
  let out = "";
  while (i >= 0 || j >= 0 || carry) {
    const da = i >= 0 ? a.charCodeAt(i) - 48 : 0;
    const db = j >= 0 ? b.charCodeAt(j) - 48 : 0;
    const sum = da + db + carry;
    out = String(sum % 2) + out;
    carry = sum >= 2 ? 1 : 0;
    i--;
    j--;
  }
  return out.replace(/^0+(?=\d)/, "");
}""",
        ],
    },
    # ------------------------------------------------------------------ 16
    "productExceptSelf": {
        "name": "productExceptSelf",
        "signature": "function productExceptSelf(nums)",
        "prompt": _prompt(
            "function productExceptSelf(nums)",
            "Return an array out of the same length as nums where out[i] is the product "
            "of all elements of nums except nums[i]. Compute it in O(n) time without "
            "division. Return [] for an empty array. Do not mutate nums.",
        ),
        "tests": [
            [[[]], []],
            [[[5]], [1]],
            [[[1, 2, 3, 4]], [24, 12, 8, 6]],
            [[[0, 1, 2]], [2, 0, 0]],
            [[[0, 0, 3]], [0, 0, 0]],
            [[[2, 3]], [3, 2]],
            [[[-2, -3, -4]], [12, 8, 6]],
            [[[7, 0]], [0, 7]],
            [[[1, 1, 1, 1]], [1, 1, 1, 1]],
            [[[10, 2, 5]], [10, 50, 20]],
            [[[-1, 2, -3]], [-6, 3, -2]],
        ],
        "reference": r"""function productExceptSelf(nums) {
  const n = nums.length;
  const out = new Array(n).fill(1);
  let prefix = 1;
  for (let i = 0; i < n; i++) {
    out[i] = prefix;
    prefix *= nums[i];
  }
  let suffix = 1;
  for (let i = n - 1; i >= 0; i--) {
    out[i] *= suffix;
    suffix *= nums[i];
  }
  return out;
}""",
        "mutants": [
            r"""function productExceptSelf(nums) {
  let total = 1;
  for (const x of nums) total *= x;
  return nums.map((x) => (x === 0 ? total : total / x));
}""",
            r"""function productExceptSelf(nums) {
  const out = [];
  let prefix = 1;
  for (let i = 0; i < nums.length; i++) {
    out.push(prefix);
    prefix *= nums[i];
  }
  return out;
}""",
        ],
    },
    # ------------------------------------------------------------------ 17
    "longestUniqueSubstring": {
        "name": "longestUniqueSubstring",
        "signature": "function longestUniqueSubstring(s)",
        "prompt": _prompt(
            "function longestUniqueSubstring(s)",
            "Return the length of the longest substring of s that contains no repeated "
            "characters. Characters are compared by exact ASCII code (case-sensitive). "
            "Return 0 for the empty string.",
        ),
        "tests": [
            [[""], 0],
            [["abcabcbb"], 3],
            [["bbbbb"], 1],
            [["pwwkew"], 3],
            [["abcdef"], 6],
            [["abba"], 2],
            [["dvdf"], 3],
            [["a b a"], 3],
            [["Aa"], 2],
            [["tmmzuxt"], 5],
            [["  "], 1],
            [["abcdeafghij"], 10],
        ],
        "reference": r"""function longestUniqueSubstring(s) {
  const last = new Map();
  let best = 0;
  let start = 0;
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (last.has(ch) && last.get(ch) >= start) start = last.get(ch) + 1;
    last.set(ch, i);
    const len = i - start + 1;
    if (len > best) best = len;
  }
  return best;
}""",
        "mutants": [
            r"""function longestUniqueSubstring(s) {
  const last = new Map();
  let best = 0;
  let start = 0;
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (last.has(ch)) start = last.get(ch) + 1;
    last.set(ch, i);
    best = Math.max(best, i - start + 1);
  }
  return best;
}""",
            r"""function longestUniqueSubstring(s) {
  return new Set(s).size;
}""",
        ],
    },
    # ------------------------------------------------------------------ 18
    "minMeetingRooms": {
        "name": "minMeetingRooms",
        "signature": "function minMeetingRooms(intervals)",
        "prompt": _prompt(
            "function minMeetingRooms(intervals)",
            "Return the minimum number of rooms needed to hold all meetings. Each "
            "interval is [start, end] with start < end and represents the half-open "
            "range [start, end). Meetings that only touch (end === next start) do not "
            "overlap. Ignore invalid intervals where start >= end. Return 0 for an empty "
            "array or when all intervals are invalid. Do not mutate intervals or its "
            "entries.",
        ),
        "tests": [
            [[[]], 0],
            [[[[0, 30], [5, 10], [15, 20]]], 2],
            [[[[7, 10], [2, 4]]], 1],
            [[[[1, 5], [5, 8]]], 1],
            [[[[1, 10], [2, 3], [3, 4], [4, 5]]], 2],
            [[[[1, 2], [2, 3], [3, 4]]], 1],
            [[[[1, 4], [2, 5], [3, 6]]], 3],
            [[[[5, 5], [3, 3]]], 0],
            [[[[4, 3], [1, 2], [2, 2]]], 1],
            [[[[1, 5], [2, 6], [5, 7], [6, 8]]], 2],
            [[[[10, 20], [1, 9], [2, 8], [3, 7]]], 3],
        ],
        "reference": r"""function minMeetingRooms(intervals) {
  const events = [];
  for (const pair of intervals) {
    if (!Array.isArray(pair) || pair.length < 2) continue;
    const s = pair[0];
    const e = pair[1];
    if (!(s < e)) continue;
    events.push([s, 1], [e, -1]);
  }
  events.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  let cur = 0;
  let best = 0;
  for (const ev of events) {
    cur += ev[1];
    if (cur > best) best = cur;
  }
  return best;
}""",
        "mutants": [
            r"""function minMeetingRooms(intervals) {
  const events = [];
  for (const [s, e] of intervals) {
    if (!(s < e)) continue;
    events.push([s, 1], [e, -1]);
  }
  events.sort((a, b) => a[0] - b[0] || b[1] - a[1]);
  let cur = 0;
  let best = 0;
  for (const ev of events) {
    cur += ev[1];
    if (cur > best) best = cur;
  }
  return best;
}""",
            r"""function minMeetingRooms(intervals) {
  return intervals.length;
}""",
        ],
    },
    # ------------------------------------------------------------------ 19
    "countIslands": {
        "name": "countIslands",
        "signature": "function countIslands(grid)",
        "prompt": _prompt(
            "function countIslands(grid)",
            "Return the number of islands in a rectangular grid of 0 (water) and 1 "
            "(land) integers. An island is a maximal group of 1 cells connected "
            "horizontally or vertically (not diagonally). Return 0 for an empty grid. "
            "Do not mutate grid.",
        ),
        "tests": [
            [[[]], 0],
            [[[[0, 0], [0, 0]]], 0],
            [[[[1]]], 1],
            [[[[1, 0, 1], [0, 1, 0], [1, 0, 1]]], 5],
            [[[[1, 1, 0, 0], [1, 0, 0, 1], [0, 0, 1, 1]]], 2],
            [[[[1, 1, 1], [0, 0, 1], [1, 1, 1]]], 1],
            [[[[1, 0, 1, 0, 1]]], 3],
            [[[[1], [0], [1], [1]]], 2],
            [[[[1, 0, 1, 0], [0, 1, 0, 1], [1, 0, 1, 0], [0, 1, 0, 1]]], 8],
            [[[[1, 1, 1, 1], [1, 0, 0, 1], [1, 0, 0, 1], [1, 1, 1, 1]]], 1],
            [[[[0, 1, 0], [1, 1, 1], [0, 1, 0]]], 1],
            [[[[1, 1, 0, 0, 1], [1, 0, 0, 0, 1], [0, 0, 1, 0, 0]]], 3],
        ],
        "reference": r"""function countIslands(grid) {
  if (grid.length === 0) return 0;
  const rows = grid.length;
  const cols = grid[0].length;
  const seen = Array.from({ length: rows }, () => new Array(cols).fill(false));
  const dirs = [[1, 0], [-1, 0], [0, 1], [0, -1]];
  let count = 0;
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      if (grid[r][c] !== 1 || seen[r][c]) continue;
      count++;
      const stack = [[r, c]];
      seen[r][c] = true;
      while (stack.length) {
        const [y, x] = stack.pop();
        for (const [dy, dx] of dirs) {
          const ny = y + dy;
          const nx = x + dx;
          if (
            ny >= 0 && ny < rows && nx >= 0 && nx < cols &&
            !seen[ny][nx] && grid[ny][nx] === 1
          ) {
            seen[ny][nx] = true;
            stack.push([ny, nx]);
          }
        }
      }
    }
  }
  return count;
}""",
        "mutants": [
            r"""function countIslands(grid) {
  if (grid.length === 0) return 0;
  const rows = grid.length;
  const cols = grid[0].length;
  const seen = Array.from({ length: rows }, () => new Array(cols).fill(false));
  const dirs = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];
  let count = 0;
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      if (grid[r][c] !== 1 || seen[r][c]) continue;
      count++;
      const stack = [[r, c]];
      seen[r][c] = true;
      while (stack.length) {
        const [y, x] = stack.pop();
        for (const [dy, dx] of dirs) {
          const ny = y + dy;
          const nx = x + dx;
          if (
            ny >= 0 && ny < rows && nx >= 0 && nx < cols &&
            !seen[ny][nx] && grid[ny][nx] === 1
          ) {
            seen[ny][nx] = true;
            stack.push([ny, nx]);
          }
        }
      }
    }
  }
  return count;
}""",
            r"""function countIslands(grid) {
  let count = 0;
  for (const row of grid) {
    for (const cell of row) {
      if (cell === 1) count++;
    }
  }
  return count;
}""",
        ],
    },
    # ------------------------------------------------------------------ 20
    "editDistance": {
        "name": "editDistance",
        "signature": "function editDistance(a, b)",
        "prompt": _prompt(
            "function editDistance(a, b)",
            "Return the minimum number of single-character insertions, deletions, or "
            "substitutions needed to turn string a into string b (Levenshtein distance). "
            "Both inputs are strings; two empty strings have distance 0.",
        ),
        "tests": [
            [["", ""], 0],
            [["a", ""], 1],
            [["", "abc"], 3],
            [["abc", "abc"], 0],
            [["kitten", "sitting"], 3],
            [["flaw", "lawn"], 2],
            [["saturday", "sunday"], 3],
            [["intention", "execution"], 5],
            [["ab", "ba"], 2],
            [["a", "b"], 1],
            [["abc", "yabd"], 2],
            [["book", "back"], 2],
        ],
        "reference": r"""function editDistance(a, b) {
  const m = a.length;
  const n = b.length;
  let prev = new Array(n + 1);
  for (let j = 0; j <= n; j++) prev[j] = j;
  for (let i = 1; i <= m; i++) {
    const cur = new Array(n + 1);
    cur[0] = i;
    for (let j = 1; j <= n; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost);
    }
    prev = cur;
  }
  return prev[n];
}""",
        "mutants": [
            r"""function editDistance(a, b) {
  const m = a.length;
  const n = b.length;
  const dp = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0));
  for (let i = 1; i <= m; i++) {
    for (let j = 1; j <= n; j++) {
      dp[i][j] = a[i - 1] === b[j - 1]
        ? dp[i - 1][j - 1] + 1
        : Math.max(dp[i - 1][j], dp[i][j - 1]);
    }
  }
  return m + n - 2 * dp[m][n];
}""",
            r"""function editDistance(a, b) {
  if (a.length !== b.length) return Math.abs(a.length - b.length);
  let d = 0;
  for (let i = 0; i < a.length; i++) {
    if (a[i] !== b[i]) d++;
  }
  return d;
}""",
        ],
    },
}
