import json,sys
p=sys.argv[1]; full=len(sys.argv)>2
for l in open(p+"/events.jsonl"):
    e=json.loads(l)
    if e.get("type")=="assistant":
        for c in e["message"]["content"]:
            if c["type"]=="tool_use": print("  >",c["name"].split("__")[-1],str(c["input"])[:140])
            if c["type"]=="text": print("TEXT",c["text"] if full else c["text"][:300])
    if e.get("type")=="user" and full:
        for c in e["message"]["content"]:
            if isinstance(c,dict) and c.get("type")=="tool_result" and c.get("is_error"): print("  !!",str(c["content"])[:300])
    if e.get("type")=="result": print("=== turn done",e.get("num_turns"),"cost",round(e.get("total_cost_usd",0),2),"dur",e.get("duration_ms",0)//1000)
