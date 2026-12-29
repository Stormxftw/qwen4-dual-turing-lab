"""Post-run grader controls, kept out of all model inputs."""
from run import l, e
from cases import TASKS, tests
import sys
from pathlib import Path

refs = {
    "lowerBound": "function lowerBound(a,x){let lo=0,hi=a.length;while(lo<hi){const mid=Math.floor((lo+hi)/2);if(a[mid]>=x)hi=mid;else lo=mid+1}return lo}",
    "unpack": r"""function unpack(s){let out='',pos=0; for(const m of s.matchAll(/([1-9][0-9]?)([a-z])/g)){if(m.index!==pos)return null;out+=m[2].repeat(Number(m[1]));pos+=m[0].length}return pos===s.length?out:null}""",
    "rotate": "function rotate(g){return (g[0]||[]).map((_,i)=>g.map(row=>row[i]).reverse())}",
    "minCoins": "function minCoins(c,t){const dp=[0];for(let i=1;i<=t;i++)dp[i]=Math.min(Infinity,...c.filter(v=>v<=i).map(v=>1+dp[i-v]));return isFinite(dp[t])?dp[t]:-1}",
    "retryIds": 'function retryIds(a){const m=new Map(a);return [...m.keys()].filter(id=>m.get(id)==="fail")}',
}
out = {}
for name, source in refs.items():
    l.TESTS = tests(name)
    r = l.check_code(source)
    n = len(TASKS[name][1])
    assert r["returncode"] == 0 and r["output"].strip() == f"{n}/{n} passed", r
    out[name] = r
l.TESTS = tests("unpack")
bad = l.check_code(
    "function unpack(s){return s==='1a2b'?'a'.repeat(10)+'b'.repeat(20):null}"
)
assert bad["returncode"] == 1 and "1a2b" in bad["error"]
out["negative_control"] = bad
l.write_json(Path(sys.argv[1]) / "controls.json", out)
print("All reference implementations passed. Deliberate error rejected.")
