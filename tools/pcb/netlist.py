import re
def parse(s):
    toks=re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+', s)
    st=[[]]
    for t in toks:
        if t=='(': st.append([])
        elif t==')': x=st.pop(); st[-1].append(x)
        elif t.startswith('"'): st[-1].append(t[1:-1].replace('\\"','"'))
        else: st[-1].append(t)
    return st[0][0]
def find(node,key): return [c for c in node if isinstance(c,list) and c and c[0]==key]
def one(node,key):
    r=find(node,key); return r[0] if r else None
def load(path):
    t=parse(open(path).read())
    comps={}
    for c in find(one(t,'components'),'comp'):
        ref=one(c,'ref')[1]; d={'value':one(c,'value')[1],'fp':(one(c,'footprint') or [0,''])[1],'props':{},'uuid':(one(c,'tstamps') or [0,''])[1],'descr':(one(c,'description') or [0,''])[1]}
        for p in find(c,'property'):
            d['props'][one(p,'name')[1]]=(one(p,'value') or [0,''])[1]
        fl=one(c,'fields')
        d['fields']={}
        if fl:
            for f in find(fl,'field'):
                d['fields'][f[1][1]]=f[2] if len(f)>2 else ''
        comps[ref]=d
    nets={}
    for n in find(one(t,'nets'),'net'):
        name=one(n,'name')[1]
        nets[name]=[(one(x,'ref')[1],one(x,'pin')[1]) for x in find(n,'node')]
    return comps,nets
