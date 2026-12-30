"""Not part of the app: works out from db.json's Git history on which day each word was added, and picks the sample words (words.json)."""
import json,subprocess,collections
g=lambda *a:subprocess.run(["git",*a],capture_output=True,text=True).stdout
log=[l.split(" ") for l in g("log","origin/main","--reverse","--format=%ad %H","--date=short","--","db.json").splitlines()]
first={}; per=[]
for d,h in log:
    try: w=json.loads(g("show",h+":db.json"))
    except Exception: continue
    new=[x["word"] for x in w if x.get("word") not in first]
    for x in new: first[x]=d
    per.append((d,len(new)))
main=json.load(open("/mnt/project-files/Moved chats/Tango-c0867650/tango-phone-backup.json"))
mw=[x["word"] for x in main["decks"]["main"]]
print(main["made"],"known",sum(w in first for w in mw),"unknown",len([w for w in mw if w not in first]))
print([w for w in mw if w not in first][:30])
print(collections.Counter(first[w][:7] for w in mw if w in first))
print([p for p in per if p[1]>15])
print(sorted(collections.Counter(first[w] for w in mw if w in first).items())[-15:])
by={x["word"]:x for x in main["decks"]["main"]}
import random
random.seed(4)
def pick(m,n):
    c=[w for w in mw if first.get(w,"").startswith(m) and len(w)<=5 and len(by[w]["meaning"])<=34 and len(by[w].get("example",""))<=30 and by[w].get("example")]
    return sorted([[w,by[w]["reading"],by[w]["meaning"],by[w]["example"],int(first[w][8:])] for w in random.sample(c,n)],key=lambda x:x[4])
print(json.dumps({"12":pick("2026-12",26),"11":pick("2026-11",20)},ensure_ascii=False))
