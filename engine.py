import json,sqlite3,random,time,re
from pathlib import Path

MODES=['全量随机','均衡随机','历史回溯','自由随机','智能随机']
DEFAULT=dict(mode=0,cool=100,gap=3,threshold=30,repeat=True,skip=False,globalCool=False,newFirst=False)
def parse(raw):
    rows=json.loads(raw)['list']
    tracks={}
    for item in rows:
        t=item.get('track') or item
        key=str(t.get('id',''))
        if key.isdecimal() and int(key)>0 and t.get('name'):
            tracks[key]=dict(id=key,title=t['name'],artist=' / '.join(a.get('name','') for a in t.get('artists',[])),duration=int(t.get('duration',0) or 0)/1000)
    if not tracks:raise ValueError('没有可用的网易云曲目')
    return list(tracks.values())

def match(rows,title,artist=''):
    def clean(s):return re.sub(r'[\s、/,，&]+','',s.casefold())
    if not title:return None
    options=[r for r in rows if clean(r['title'])==clean(title)]
    if artist:
        exact=[r for r in options if clean(r['artist'])==clean(artist)]
        if len(exact)==1:return exact[0]
        options=[r for r in options if clean(artist) in clean(r['artist']) or clean(r['artist']) in clean(artist)]
    return options[0] if len(options)==1 else None

class Library:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS lists(name TEXT PRIMARY KEY,round INTEGER,tracks TEXT,queue TEXT);
        CREATE TABLE IF NOT EXISTS events(name TEXT,round INTEGER,id TEXT,ts REAL,title TEXT,artist TEXT,kind TEXT);
        CREATE INDEX IF NOT EXISTS lookup ON events(name,round,id);
        """)
    def names(self):return [r[0] for r in self.db.execute('select name from lists order by rowid desc')]
    def save(self,name,tracks):
        old=self.read(name)[1]
        dates={r['id']:r.get('added',0) for r in old}
        now=time.time()
        for t in tracks:t['added']=dates.get(t['id'],now if old else 0)
        with self.db:self.db.execute("insert into lists values(?,1,?,'[]') on conflict(name) do update set tracks=excluded.tracks",(name,json.dumps(tracks)))
    def read(self,name):
        row=self.db.execute('select round,tracks,queue from lists where name=?',(name,)).fetchone()
        return (row[0],json.loads(row[1]),json.loads(row[2])) if row else (1,[],[])
    def reset(self,name):
        with self.db:self.db.execute("update lists set round=round+1,queue='[]' where name=?",(name,))
    def record(self,name,song,kind='play'):
        n=self.db.execute('select round from lists where name=?',(name,)).fetchone()[0]
        with self.db:self.db.execute('insert into events values(?,?,?,?,?,?,?)',(name,n,song['id'],time.time(),song['title'],song['artist'],kind))
    def arrange(self,name,c,shuffle=False):
        n,rows,order=self.read(name)
        stats={k:(count,last) for k,count,last in self.db.execute("select id,count(*),max(ts) from events where name=? and kind='play' group by id",(name,))}
        done={k for k, in self.db.execute("select id from events where name=? and round=? and kind in ('play','pass')",(name,n))}
        for r in rows:
            r['count'],r['last']=stats.get(r['id'],(0,0))
            r['done']=r['id'] in done
        mode=c['mode']
        pool={r['id']:r for r in rows if mode!=0 or not r['done']}
        out=[pool.pop(k) for k in order if k in pool] if not shuffle else []
        tail=list(pool.values())
        random.shuffle(tail)
        if mode!=3:
            recent={k for k, in self.db.execute("select id from events where (name=? or ?) and kind='play' order by rowid desc limit ?",(name,c['globalCool'],c['cool']))}
            now=time.time()
            def key(r):
                age=min(90,(now-r['last'])/86400)
                w=[1,1/(1+r['count']),1+age,1,(1+age)**.5/(1+r['count'])**.5][mode]
                if c['newFirst'] and r['added']>now-604800:w*=2
                return (r['id'] in recent,random.expovariate(w))
            tail.sort(key=key)
            if c['gap']:
                artists=[r['artist'] for r in out[-c['gap']:]]
                for i in range(len(tail)):
                    for j in range(i,min(i+40,len(tail))):
                        if (tail[j]['id'] in recent)!=(tail[i]['id'] in recent):break
                        if tail[j]['artist'] not in artists:
                            tail[i],tail[j]=tail[j],tail[i];break
                    artists=(artists+[tail[i]['artist']])[-c['gap']:]
        out.extend(tail)
        ids=[r['id'] for r in out]
        if ids!=order:
            with self.db:self.db.execute('update lists set queue=? where name=?',(json.dumps(ids),name))
        return n,rows,out
    def rotate(self,name,key):
        _,_,q=self.read(name)
        if key in q:
            q.remove(key);q.append(key)
            with self.db:self.db.execute('update lists set queue=? where name=?',(json.dumps(q),name))
    def history(self,name):
        return [dict(title=t,artist=a,info=time.strftime('%m/%d  %H:%M',time.localtime(ts))+('   跳过' if k!='play' else '')) for t,a,ts,k in self.db.execute('select title,artist,ts,kind from events where name=? order by rowid desc limit 500',(name,))]

class Counter:
    def __init__(self):
        self.key=None;self.elapsed=0;self.counted=False;self.tick=0;self.pos=None;self.active=False
    def sample(self,key,active,pos,duration,threshold,now):
        if key!=self.key or (self.pos is not None and pos is not None and pos<2 and self.pos>max(4,duration-4) and duration>0):
            self.__init__();self.key=key
        dt=now-self.tick
        if self.active and active and 0<dt<3:
            self.elapsed+=dt
        self.tick=now;self.pos=pos;self.active=active
        if key and not self.counted and self.elapsed>=min(threshold,duration/2 if duration>0 else threshold):
            self.counted=True;return True
        return False
