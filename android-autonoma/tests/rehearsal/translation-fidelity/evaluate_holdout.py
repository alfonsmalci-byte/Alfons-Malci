"""Independent labeled review; neither inference nor general error-rate estimate."""
from collections import Counter, defaultdict
from pathlib import Path
import json
from fidelity import check

def evaluate(examples):
    matrix=defaultdict(Counter)
    noncoverage=[]
    for key,label,source,target in examples:
        status=check(source,target)
        matrix[label][status]+=1
        if status=="DETECTED_VALUES_PRESERVED" and label!="faithful":
            noncoverage.append(key)
        print(f"{label:10s} {status:26s} {key}")
    print(json.dumps({row:dict(scores) for row,scores in matrix.items()},sort_keys=True))
    print("Non-coverage (bad meaning despite preserved recognized values):", ", ".join(noncoverage))
    return matrix

if __name__=="__main__":
    path=Path(__file__).with_name("holdout.json")
    evaluate(json.loads(path.read_text(encoding="utf-8")))
