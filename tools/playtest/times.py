import json,sys
from datetime import datetime
t0=None
for l in open(sys.argv[1]+"/events.jsonl"):
    e=json.loads(l);ts=e.get("timestamp")
    if ts:
        t=datetime.fromisoformat(ts.replace("Z","+00:00"));t0=t0 or t;d=int((t-t0).total_seconds())
    else:d=-1
    if e.get("type")=="assistant":
        for c in e["message"]["content"]:
            who="  sub" if e.get("parent_tool_use_id") else "MAIN"
            if c["type"]=="tool_use":print(d,who,c["name"].split("__")[-1],str(c["input"])[:110].replace("\n"," "))
            elif c["type"]=="text":print(d,who,"TEXT",c["text"][:80].replace("\n"," "))
    if e.get("type")=="user":
        for c in e["message"]["content"]:
            if isinstance(c,dict) and c.get("is_error"):print(d,"   ERR",str(c["content"])[:160])
    if e.get("type")=="result":print("== turn",e.get("duration_ms",0)//1000,"s",round(e.get("total_cost_usd",0),2))
