#!/usr/bin/env python3
"""Simulated Party Mode: a persistent Claude Code DM process + LLM players on the real HTTP/WS page API.
Needs the websockets package. party.py --plugin P --out O --port 81xx --players "Teasel Underbough=Sam:persona.txt" ... --minutes 30 --posts 8"""
import tempfile,uuid,argparse,json,os,subprocess,sys,time,threading,queue,random,asyncio,urllib.request
from pathlib import Path
import websockets
ap=argparse.ArgumentParser()
ap.add_argument("--plugin",required=True);ap.add_argument("--out",required=True);ap.add_argument("--port",type=int,required=True)
ap.add_argument("--opening",required=True);ap.add_argument("--players",nargs="+",required=True)
ap.add_argument("--minutes",type=float,default=30);ap.add_argument("--posts",type=int,default=8)
ap.add_argument("--dm-model",default="sonnet");ap.add_argument("--player-model",default="haiku")
ap.add_argument("--seed-project");ap.add_argument("--nudge",action="store_true",help="send 'check now' instead of relying on the watcher")
ap.add_argument("--bypass",action="store_true",help="required: the DM process runs without permission prompts")
ap.add_argument("--dm20",help="a dm20-protocol executable to use instead of the plugin's pinned one")
ap.add_argument("--no-table",action="store_true",help="the plugin under test predates the /table page data")
a=ap.parse_args()
if not a.bypass: sys.exit("The simulated DM runs with every permission prompt switched off. Use a container or a machine you don't mind, and pass --bypass.")
out=Path(a.out).resolve();proj=out/"project";out.mkdir(parents=True,exist_ok=True)
if a.seed_project:
    import shutil;shutil.copytree(a.seed_project,proj)
proj.mkdir(parents=True,exist_ok=True)
env={k:v for k,v in os.environ.items() if k not in("CLAUDE_CODE_SESSION_ID","CLAUDE_CODE_MESSAGING_SOCKET","CLAUDE_CODE_CHILD_SESSION","CLAUDE_CODE_REMOTE_SDK_URL","CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD","CLAUDE_CODE_REMOTE","CLAUDE_CODE_REMOTE_ENVIRONMENT_TYPE","CLAUDE_CODE_REMOTE_SESSION_ID","CLAUDE_CODE_HOSTED_DESKTOP","CLAUDE_CODE_CONTAINER_ID")}
env["CLAUDE_PROJECT_DIR"]=str(proj)
if a.dm20: env["DND_DM_DM20_CMD"]=str(Path(a.dm20).resolve())
log=open(out/"events.jsonl","w");lock=threading.Lock();t0=time.time()
dm=subprocess.Popen(["claude","-p","--input-format","stream-json","--output-format","stream-json","--verbose","--session-id",str(uuid.uuid4()),"--plugin-dir",a.plugin,"--setting-sources","project","--model",a.dm_model,"--permission-mode","bypassPermissions"],cwd=proj,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=open(out/"dm.err","w"),text=True,bufsize=1)
idle=threading.Event();stats=[]
def rd():
    tools=[]
    for l in dm.stdout:
        log.write(l);log.flush()
        try:e=json.loads(l)
        except ValueError:continue
        if e.get("type")=="assistant":
            idle.clear();tools+=[c["name"].split("__")[-1] for c in e["message"]["content"] if c["type"]=="tool_use"]
        if e.get("type")=="result":
            stats.append(dict(at=round(time.time()-t0),tools=tools,cost=e.get("total_cost_usd"),sec=(e.get("duration_ms") or 0)//1000));tools=[]
            (out/"stats.json").write_text(json.dumps(stats,indent=1));idle.set()
threading.Thread(target=rd,daemon=True).start()
def tell(t):
    with lock: idle.clear();dm.stdin.write(json.dumps({"type":"user","message":{"role":"user","content":t}})+"\n");dm.stdin.flush()
tell(Path(a.opening).read_text().replace("{port}",str(a.port)))
tr=open(out/"transcript.md","w");waits=[]
def rec(who,text): tr.write(f"## [{round(time.time()-t0)}s] {who}\n\n{text}\n\n");tr.flush()
end=t0+a.minutes*60
def find_links():
    """player links as printed to the DM by start_party_mode"""
    import re
    text=(out/"events.jsonl").read_text()
    return re.findall(r"http://[^\s\"\\]+?/play\?token=([A-Za-z0-9_\-]+)",text)
def who(tok):
    try:
        h=urllib.request.urlopen(f"http://127.0.0.1:{a.port}/play?token={tok}",timeout=5).read().decode()
        import re
        m=re.search(r"PARTY_CONFIG\s*=\s*(\{.*?\});",h,re.S);
        return h if not m else m.group(1)
    except Exception as x: return ""
async def player(char,name,persona,tok):
    feed=[];posted=0;last_post=0;new=asyncio.Event()
    async def listen():
        while time.time()<end:
            try:
                async with websockets.connect(f"ws://127.0.0.1:{a.port}/ws?token={tok}") as ws:
                    async for m in ws:
                        m=json.loads(m)
                        if m.get("type") in("narrative","private"):
                            for k in("narrative","private"):
                                t=(m.get(k) or "").strip()
                                key=(m.get("id") or m.get("response_id") or m.get("timestamp"),k)
                                if t and key not in seen:
                                    seen.add(key);feed.append(("PRIVATE NOTE FROM DM" if k=="private" else "DM",t));new.set()
                                    if last_post[0] and k: waits.append(round(time.time()-last_post[0]));last_post[0]=0
                        if m.get("type")=="ping": await ws.send(json.dumps({"type":"pong"}))
            except Exception: await asyncio.sleep(2)
    seen=set();last_post=[0];task=asyncio.create_task(listen())
    while time.time()<end and posted<a.posts:
        await new.wait() if feed==[] or last_post[0] else await asyncio.sleep(0)
        await asyncio.sleep(random.uniform(3,15))
        new.clear()
        tb=await asyncio.to_thread(lambda:urllib.request.urlopen(f"http://127.0.0.1:{a.port}/table?token={tok}",timeout=10).read().decode()) if not a.no_table else "{}"
        page=json.loads(tb)
        for o in page.pop("theirs",None) or []:   # a table that shares posts: the others' appear in the feed
            if o["id"] not in seen: seen.add(o["id"]);feed.append((f"{o['from']}'S PLAYER WROTE",o["text"]))
        page.pop("mine",None);tb=json.dumps(page)
        prompt=Path(persona).read_text()+f"\n\nYou play {char}. Your post {posted+1} of about {a.posts}.\n\n=== YOUR PHONE PAGE: FEED ===\n"+"\n\n".join(f"[{w}] {t}" for w,t in feed[-24:])+f"\n\n=== YOUR PHONE PAGE: MAP/TURN/JOURNAL DATA ===\n{tb[:5000]}\n\n=== Reply with ONLY your next post (1-3 sentences), or start with 'WHISPER: ' for a private one, or exactly WAIT if it's clearly someone else's moment (their turn in a fight). ==="
        r=await asyncio.to_thread(lambda:subprocess.run(["claude","-p","--model",a.player_model,"--setting-sources","project","--tools","","--output-format","text"],input=prompt,capture_output=True,text=True,cwd=tempfile.gettempdir(),env=env,timeout=300).stdout.strip())
        if new.is_set() and random.random()<.5: continue   # something arrived while typing
        if '5-hour limit' in r: print('LIMIT');return
        if not r or r.upper().startswith("WAIT"):
            try: await asyncio.wait_for(new.wait(),90)
            except asyncio.TimeoutError: pass
            continue
        priv=r.upper().startswith("WHISPER:");body=r.split(":",1)[1].strip() if priv else r
        req=urllib.request.Request(f"http://127.0.0.1:{a.port}/action?token={tok}",data=json.dumps({"action":body,"private":priv}).encode(),headers={"Content-Type":"application/json"})
        try:
            await asyncio.to_thread(lambda:urllib.request.urlopen(req,timeout=10).read());posted+=1;last_post[0]=time.time();feed.append((f"YOU{' (whisper)' if priv else ''}",body));rec(f"{name} as {char}{' (WHISPER)' if priv else ''}",body)
            if a.nudge and idle.is_set(): tell("check now")
        except urllib.error.HTTPError as x:
            rec(f"!! {name} blocked",x.read().decode());feed.append(("PAGE",f"Your post was refused: not your turn yet."));await asyncio.wait([asyncio.create_task(new.wait())],timeout=90)
    if task: await asyncio.sleep(0)
    while time.time()<end and last_post[0]: await asyncio.sleep(2)
    task.cancel()
async def main():
    toks=[]
    while time.time()<t0+400:
        toks=list(dict.fromkeys(find_links()))
        if len(toks)>=len(a.players): break
        await asyncio.sleep(2)
    print("links after",round(time.time()-t0),"s:",len(toks))
    pages={};js=[]
    for _ in range(20):
        pages={t:who(t) for t in toks}
        if all(any(x.split("=")[0] in h for h in pages.values()) for x in a.players): break
        await asyncio.sleep(2)
    for spec in a.players:
        char,rest=spec.split("=",1);name,persona=rest.split(":",1)
        tok=next((t for t,h in pages.items() if char in h),None)
        if not tok: print("no link for",char);continue
        js.append(player(char,name,persona,tok))
    global narr
    async def tee():
        """everything the DM sent, for the transcript"""
        done=0
        while True:
            for p in proj.glob("dnd/campaigns/*/party/responses.jsonl"):
                L=p.read_text().splitlines()
                for l in L[done:]:
                    e=json.loads(l)
                    if (e.get("narrative") or "").strip(): rec("DM to all",e["narrative"])
                    for k,v in (e.get("private_messages") or e.get("private") or {}).items(): rec(f"DM privately to {k}",v)
                done=len(L)
            await asyncio.sleep(2)
    tt=asyncio.create_task(tee())
    await asyncio.gather(*js);await asyncio.sleep(5);tt.cancel()
asyncio.run(main())
(out/"waits.json").write_text(json.dumps(waits))
print("done; waits",waits,"cost",stats[-1]["cost"] if stats else None,"min",round((time.time()-t0)/60,1))
try: dm.stdin.close();dm.wait(20)
except Exception: dm.terminate()
