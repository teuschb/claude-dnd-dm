#!/usr/bin/env python3
"""Simulated solo session: a real Claude Code DM process (plugin loaded) vs an LLM player."""
import tempfile, uuid, argparse, json, os, subprocess, sys, time, threading, queue, shutil
from pathlib import Path
ap=argparse.ArgumentParser()
ap.add_argument("--plugin",required=True); ap.add_argument("--out",required=True)
ap.add_argument("--opening",required=True,help="file: first message to DM")
ap.add_argument("--player",required=True,help="file: player persona")
ap.add_argument("--turns",type=int,default=14); ap.add_argument("--dm-model",default="sonnet")
ap.add_argument("--player-model",default="haiku"); ap.add_argument("--optin",action="store_true")
ap.add_argument("--final",default=""); ap.add_argument("--seed-project")
ap.add_argument("--timeout",type=int,default=900)
ap.add_argument("--bypass",action="store_true",help="required: the DM process runs without permission prompts")
ap.add_argument("--dm20",help="a dm20-protocol executable to use instead of the plugin's pinned one")
a=ap.parse_args()
if not a.bypass: sys.exit("The simulated DM runs with every permission prompt switched off. Use a container or a machine you don't mind, and pass --bypass.")
out=Path(a.out).resolve(); proj=out/"project"; out.mkdir(parents=True,exist_ok=True)
if a.seed_project: shutil.copytree(a.seed_project,proj)
proj.mkdir(exist_ok=True)
env={k:v for k,v in os.environ.items() if k not in("CLAUDE_CODE_SESSION_ID","CLAUDE_CODE_MESSAGING_SOCKET","CLAUDE_CODE_CHILD_SESSION","CLAUDE_CODE_REMOTE_SDK_URL","CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD","CLAUDE_CODE_REMOTE","CLAUDE_CODE_REMOTE_ENVIRONMENT_TYPE","CLAUDE_CODE_REMOTE_SESSION_ID","CLAUDE_CODE_HOSTED_DESKTOP","CLAUDE_CODE_CONTAINER_ID")}
env["CLAUDE_PROJECT_DIR"]=str(proj)
if a.dm20: env["DND_DM_DM20_CMD"]=str(Path(a.dm20).resolve())
if a.optin: subprocess.run([sys.executable,f"{a.plugin}/scripts/dnd_setup.py","optin"],cwd=proj,env=env,check=True,stdout=subprocess.DEVNULL)
log=open(out/"events.jsonl","w"); tr=open(out/"transcript.md","w")
dm=subprocess.Popen(["claude","-p","--input-format","stream-json","--output-format","stream-json","--verbose","--session-id",str(uuid.uuid4()),"--plugin-dir",a.plugin,"--setting-sources","project","--model",a.dm_model,"--permission-mode","bypassPermissions"],cwd=proj,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=open(out/"dm.err","w"),text=True,bufsize=1)
q=queue.Queue()
def rd():
    for l in dm.stdout: q.put(l)
    q.put(None)
threading.Thread(target=rd,daemon=True).start()
stats=[]
def ask(text):
    dm.stdin.write(json.dumps({"type":"user","message":{"role":"user","content":text}})+"\n"); dm.stdin.flush()
    t=time.time(); tools=[]; texts=[]
    while True:
        try: l=q.get(timeout=a.timeout)
        except queue.Empty: return "[[TIMEOUT]]"
        if l is None: return "[[DM PROCESS ENDED]]"
        log.write(l); log.flush(); e=json.loads(l)
        if e.get("type")=="assistant" and not e.get("parent_tool_use_id"):
            for c in e["message"]["content"]:
                if c["type"]=="tool_use": tools.append(c["name"].split("__")[-1])
                if c["type"]=="text": texts.append(c["text"])
        if e.get("type")=="result":
            u=e.get("usage",{}); stats.append(dict(sec=round(time.time()-t),tools=tools,cost=e.get("total_cost_usd"),err=e.get("is_error")))
            (out/"stats.json").write_text(json.dumps(stats,indent=1))
            return "\n\n".join(texts)
hist=[]
def player(n):
    p=Path(a.player).read_text()+f"\n\nThis is your turn {n} of {a.turns}.\n\n=== THE GAME SO FAR ===\n"+"\n\n".join(hist)+"\n\n=== Write ONLY your next message to the DM (1-4 sentences, as a real player would type). ==="
    r=subprocess.run(["claude","-p","--model",a.player_model,"--setting-sources","project","--tools","","--output-format","text"],input=p,capture_output=True,text=True,cwd=tempfile.gettempdir(),env=env,timeout=300)
    return r.stdout.strip()
def rec(who,t): hist.append(f"[{who}] {t}"); tr.write(f"## {who}\n\n{t}\n\n"); tr.flush()
msg=Path(a.opening).read_text(); rec("PLAYER",msg); r=ask(msg); rec("DM",r)
for n in range(1,a.turns+1):
    if r.startswith("[["): break
    msg=player(n)
    if "5-hour limit" in msg+r: break
    rec("PLAYER",msg); r=ask(msg); rec("DM",r)
if a.final and not r.startswith("[["): rec("PLAYER",a.final); rec("DM",ask(a.final))
dm.stdin.close()
try: dm.wait(30)
except Exception: dm.terminate()
print("done",out,len(stats),"turns",stats[-1]["cost"] if stats else None)
