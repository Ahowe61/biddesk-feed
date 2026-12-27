"""Builds jobs.json, the one file the website map reads.
python3 -I build_feed.py <bids file> <where to save refs.json, OUTSIDE this repo> [<mapjobs file>]
This repo is public: no bid title, agency, contractor, solicitation number or link goes in it."""
import json,math,re,sys,time,hashlib,os
os.environ['TZ']='America/Los_Angeles';time.tzset();HERE=os.path.dirname(os.path.abspath(__file__));src,refs=sys.argv[1:3]
if os.path.abspath(refs).startswith(HERE+os.sep):sys.exit('refs.json must stay out of this repo')
maps=sys.argv[3] if len(sys.argv)>3 else None;C0=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'counties.json')));cs=C0['counties'];K=C0['proj']
r=math.radians
def xy(lon,lat):
    q=math.sqrt(K['C']-2*K['n']*math.sin(r(lat)))/K['n'];t=K['n']*(r(lon)-K['l0']);return (q*math.sin(t)-K['x0'])*K['S'],(-(K['R0']-q*math.cos(t))-K['y0'])*K['S']
def inside(x,y,q):
    c=False
    for i in range(len(q)):
        (a,b),(d,e)=q[i-1],q[i]
        if (b>y)!=(e>y) and x<(d-a)*(y-b)/(e-b)+a:c=not c
    return c
T={'Landscaping':'Landscaping','Tree service':'Tree service','Painting':'Painting','Fencing':'Fencing','HVAC':'HVAC','Roofing':'Roofing','Electrical':'Electrical','Plumbing':'Plumbing','General':'General building','Janitorial':'Janitorial','Cleaning':'Janitorial','Synthetic turf':'Synthetic turf'}
today=time.strftime('%Y-%m-%d');J=[];R={};used=set()
def spread(o,b):
    # a job that covers several counties gets a light in each. g is the real job number, and the price stays on the first light only.
    for i,a in enumerate(b.get('also') or []):
        x,y=xy(a['lng'],a['lat']);k=next((n for n,q in enumerate(cs) if any(inside(x,y,z) for z in q['r'])),None)
        if k is None:continue
        n=20000+(o['n']%1000)*20+i
        while n in used:n+=1
        used.add(n);J.append({**{z:v for z,v in o.items() if z not in('p','yr')},'n':n,'g':o['n'],'c':a['city'],'x':round(x,1),'y':round(y,1),'k':k,'a':round(a['lat'],2),'o':round(a['lng'],2)})

for l in open(src):
    i=l.find('{')
    try:d=json.loads(l[i:])
    except:continue
    b=d.get('data');c=(b or {}).get('chk') or {}
    if not b or b.get('status')!='Found' or b.get('hold') or b.get('claimedBy') or c.get('verdict') not in('ok','warn') or (b.get('due')or'')<=today or not b.get('lat') or b.get('trade') not in T:continue
    w=c.get('walk') if isinstance(c.get('walk'),dict) else {};wd=''
    if w.get('mandatory'):
        m=re.search(r'20\d\d-\d\d-\d\d',w.get('date')or'');wd=m[0] if m else 'ask'
        if m and wd<today:continue
    x,y=xy(b['lng'],b['lat']);k=next((n for n,q in enumerate(cs) if any(inside(x,y,z) for z in q['r'])),None)
    if k is None:k=min(range(len(cs)),key=lambda n:min(math.hypot(x-p[0],y-p[1]) for q in cs[n]['r'] for p in q))
    n=int(hashlib.sha1(d['id'].encode()).hexdigest(),16)%9000+1000
    while n in used:n=n%9999+1
    used.add(n);R[n]=d['id']
    o={'n':n,'t':T[b['trade']],'c':re.split(r'[(,/]',b['city'])[0].replace(' area','').strip(),'d':b['due'],'x':round(x,1),'y':round(y,1),'k':k,'a':round(b['lat'],2),'o':round(b['lng'],2)}
    v=str(b.get('value')or'')
    m=re.search(r'\$\s?([\d,]{5,})',v)
    if m and not re.search(r'reject|cap|award|contract|bids:|per hour',v,re.I):o['p']=int(m[1].replace(',',''))
    else:
        m=re.search(r'estimated budget is about \$([\d,]{5,}) a year',str(b.get('note')or''))
        if m:o['p']=int(m[1].replace(',',''));o['yr']=1
    lic=[];[lic.append(z) for z in re.findall(r'\bC-\d+\b|\bD-?\d+\b|\bB\b|(?<=Class )A\b|\bA(?= (?:and/)?or )',str(c.get('license')or'')) if z not in lic]
    if lic:o['l']=lic[:4]
    if wd:o['w']=wd
    if b.get('sbOnly') or re.search(r'only (?:state-)?certified small|certified small businesses only|small and micro businesses only|open only to|Small Business and Micro Business contractors',json.dumps([b.get('note'),c.get('issues')])):o['s']=1
    J.append(o);spread(o,b)
# map jobs: open public work outside our trades or size, seen on the agency's own page by the sweep
for l in (open(maps) if maps else []):
    i=l.find('{')
    try:d=json.loads(l[i:]);b=d['data']
    except:continue
    if b.get('status')!='Open' or (b.get('due')or'')<=today or not b.get('lat'):continue
    x,y=xy(b['lng'],b['lat']);k=next((n for n,q in enumerate(cs) if any(inside(x,y,z) for z in q['r'])),None)
    if k is None:continue
    n=int(hashlib.sha1(d['id'].encode()).hexdigest(),16)%9000+1000
    while n in used:n=n%9999+1
    used.add(n);R[n]='mapjobs/'+d['id'];o={'n':n,'t':T.get(b.get('trade'),re.sub(r'[^A-Za-z /-]','',str(b.get('trade')or'General building'))[:24]),'c':re.split(r'[(,/]',str(b.get('city')))[0].strip(),'d':b['due'],'x':round(x,1),'y':round(y,1),'k':k,'a':round(b['lat'],2),'o':round(b['lng'],2)}
    m=re.search(r'\$\s?([\d,]{5,})',str(b.get('value')or''))
    if m:o['p']=int(m[1].replace(',',''))
    o['q']=1
    if b.get('sbOnly'):o['s']=1
    J.append(o);spread(o,b)
J.sort(key=lambda o:o['d'])
f=os.path.join(HERE,'jobs.json');old=len(json.load(open(f))['jobs']) if os.path.exists(f) else 0
if len(J)<max(20,old*.6):sys.exit('STOP: only %d jobs, there were %d. Input looks incomplete, jobs.json not changed.'%(len(J),old))
json.dump({'updated':int(time.time()*1000),'jobs':J},open(f,'w'),separators=(',',':'))
json.dump({str(k):v for k,v in R.items()},open(refs,'w'))
print(len(J),'jobs,',len({o['k'] for o in J}),'of 58 counties')
