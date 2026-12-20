import sys, json
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import recompute_combined as R
from collections import Counter
IN=R.IN
rows,_=R.holdout()
res={}
M={a:R.metrics(rows,a) for a in("structured","gpt","gemma","a_full_info")}
res["pairs"]={f"{a}_vs_{b}":R.paired(rows,a,b) for a,b in(("gpt","gemma"),("gpt","structured"),("gemma","structured"))}
byid={r["id"]:r for r in rows}
rs={}
for a in("gpt","gemma"):
    d=json.load(open(IN/f"closed_holdout_{a}_resume.json")); rs[a]=[c["case_id"] for c in d["cases"]]
    res[f"{a}_resume_usage"]={"patient":d["patient_usage"],"extractor":{k:d["extractor_usage"].get(k) for k in("calls_used","new_calls","reused_earlier_run","cost_this_run_usd","cost_total_usd","failed")},
      "meta":{k:d["meta"].get(k) for k in("started_at","finished_at","wall_s","errored_again","not_attempted")}}
    sub=[byid[i] for i in rs[a]]
    res[f"{a}_resume_n"]=len(sub)
    res[f"{a}_resume_metrics"]=R.metrics(sub,a)
    res[f"{a}_resume_truth"]=dict(Counter(r["truth"]["label"] for r in sub))
    res[f"{a}_prior_metrics"]=R.metrics([r for r in rows if r["id"] not in set(rs[a])],a)
    # new-case membership in error lists
    m=M[a]; new=set(rs[a]); mem={}
    for k in("hs_miss","t0_under_strict_cases","t0_under_nurse_cases","t1_under_strict_cases","t1_under_nurse_cases","over_to_t0_from_t2_4_cases","false_hs"):
        mem[k]=[x["id"] for x in m[k] if x["id"] in new]
    mem["under_all_strict_ids"]=[i for i in m["under_all_strict_ids"] if i in new]
    mem["over_ids"]=[i for i in m["over_ids"] if i in new]
    res[f"{a}_new_in_errors"]=mem
# T9 breakdown & stop
for a in("structured","gpt","gemma"):
    t9=[r for r in rows if r["sys"][a]["tier"]==9 and not r["sys"][a]["hs"]]
    res[f"t9_{a}"]={"n":len(t9),"stop":dict(Counter(r["sys"][a]["stop"] for r in t9)),"stop_all":dict(Counter(r["sys"][a]["stop"] for r in rows)),
      "fb":dict(Counter(r["sys"][a]["fb"] for r in t9)),"by_truth":M[a]["t9_by_truth"],
      "t9_ids":[r["id"] for r in t9]}
# chest floor
for a in("structured","gpt","gemma"):
    res[f"cf_{a}"]=M[a]["t3_truth_t2_chest_floor_consensus"]
# gemma vs gpt discord ids with detail
res["M"]={a:{k:v for k,v in M[a].items() if k in("hs_miss","t0_under_strict_cases","t0_under_nurse_cases","t1_under_strict_cases","t1_under_nurse_cases","over_to_t0_from_t2_4_cases","false_hs","under_all_strict_ids","over_ids","premature","confusion")} for a in M}
# a_full for T2-4->T0
res["a_over_t24"]=[x["id"] for x in M["a_full_info"]["over_to_t0_from_t2_4_cases"]]
res["truth_of_T24_T0_in_a"]={a:[(x["id"], x["id"] in res["a_over_t24"]) for x in M[a]["over_to_t0_from_t2_4_cases"]] for a in("structured","gpt","gemma")}
json.dump(res,open(R.OUT/"extra_results.json","w"),ensure_ascii=False,indent=1)
