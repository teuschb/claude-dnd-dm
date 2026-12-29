"""Four blind judges compare two runs: judge.py <run dir A> <run dir B> <out.md> [turns, default 14; use 999 for a party]"""
import subprocess,sys,re,tempfile
from pathlib import Path
new,old,tag=sys.argv[1:4];N=int(sys.argv[4]) if len(sys.argv)>4 else 14
def load(r):
    t=(Path(r)/'transcript.md').read_text();t=t.replace("The plan is written.\n","");p=re.split(r'(?m)^(?=## )',t);return "".join(p[:2*N+1])[:60000]
R="""You are judging two transcripts of Claude running a D&D session as Dungeon Master, for the same player persona and premise. The human messages differ because the player improvises: judge only the DM. Be impartial; ties are fine; do not reward length. Score each 1-10 with one short piece of evidence:
1 story moves (things change, NPCs act on their own, scenes end)
2 personal stake for the character
3 facts kept straight (positions, promises, who knows what, agreed flavour); list any contradiction you find
4 rules and dice handled fairly, failures bite, nothing invented
5 prose and dialogue; pace; not too long, not repetitive
6 player agency: ends on real choices, doesn't act for the player or nag
Then: overall winner (A, B or tie), how confident (0-100), the single worst DM moment in each, and the one change that would most improve each."""
def run(i):
    flip=i%2==1;a,b=(old,new) if flip else (new,old)
    p=R+f"\n\n=== TRANSCRIPT A ===\n{load(a)}\n\n=== TRANSCRIPT B ===\n{load(b)}\n\nEnd with one line of JSON: {{\"A\":[six scores],\"B\":[six scores],\"winner\":\"A|B|tie\",\"confidence\":n}}"
    r=subprocess.run(["claude","-p","--model","sonnet","--setting-sources","project","--tools","","--output-format","text"],input=p,capture_output=True,text=True,cwd=tempfile.gettempdir()).stdout
    return f"##### judge {i}: A={a} B={b}\n{r}\n"
from concurrent.futures import ThreadPoolExecutor
out="".join(ThreadPoolExecutor(4).map(run,range(4)));Path(tag).write_text(out);print(*re.findall(r'\{"A".*',out),sep='\n')
