"""Pipeline do Mercado da Bola.
  python3 pipeline/mdb.py prep RESULTADO1.json [RESULTADO2.json ...]   -> filtra posts novos, salva /tmp/mdb_cand.json e imprime "id|rede|trecho" para classificar
  python3 pipeline/mdb.py add CLASSIFICACAO.txt                         -> grava as classificações no pipeline/state.json
  python3 pipeline/mdb.py build                                         -> regera public/data.json
Classificação, uma linha por id: id|CAT  ou  id|R|Jogador>Origem>Destino>Estágio;...
CAT: R rumor, O opinião, F fora do tema, G futebol sem rumor, D dirigente/técnico, X transferência fora da Série A
Estágio: E especulação, S sondagem, N negociação, A acertado (jornalista/fonte), O oficial (anúncio do clube), X esfriou
O repositório é público: state.json guarda só link, rede, autor, data, curtidas, fonte e movimentos. Nunca texto de post nem ids da Stilingue."""
import json,re,html,sys,os,hashlib,collections,datetime as dt
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SF=os.path.join(ROOT,'pipeline','state.json');CAND='/tmp/mdb_cand.json'
A=['Athletico','Atlético-MG','Bahia','Bragantino','Corinthians','Coritiba','Cruzeiro','Flamengo','Fluminense','Fortaleza','Grêmio','Juventude','Mirassol','Novorizontino','Palmeiras','Santos','São Paulo','Vasco','Vila Nova','Vitória']
ST={'E':'Especulação','S':'Sondagem','N':'Negociação','A':'Acertado','O':'Oficial','X':'Esfriou'}
ORDK={'E':0,'S':1,'N':2,'A':3,'O':4}
ORD={'Especulação':0,'Sondagem':1,'Negociação':2,'Acertado':3,'Oficial':4,'Esfriou':-1}
BAD={'atenção','dias','informações','ge','transferencias','globo','imagem','foto'}
CLUB=r'athletico|furacão|atlético|galo|bahia|esquadrão|bragantino|corinthians|timão|coritiba|coxa|cruzeiro|raposa|flamengo|mengão|fluminense|fortaleza|grêmio|gremio|juventude|mirassol|novorizontino|palmeiras|verdão|santos|peixe|são paulo|spfc|tricolor|vasco|vila nova|vitória|leão|internacional|inter|botafogo|goiás'
VERB=r'contrat|reforç|sond|propost|negoci|acert|emprést|interess|encaminh|fech|anunci|oficializ|assin|chega|deixa|saída|mira|alvo|oferec|recus|desist|libera|vend|compra|troca'
POS=r'jogador|atacante|zagueiro|lateral|volante|meia|goleiro|centroavante|ponta|meio-campista|camisa|reforço|garoto|joia'
h=lambda u:hashlib.sha1(u.encode()).hexdigest()[:12]
def load(): return json.load(open(SF)) if os.path.exists(SF) else {'seen':[],'posts':[]}
def save(s): json.dump(s,open(SF,'w'),ensure_ascii=False,separators=(',',':'))
def clean(t):
    t=re.sub(r'<br\s*/?>',' ',t or '');t=re.sub(r'<[^>]+>','',t);t=html.unescape(t);return re.sub(r'\s+',' ',t).strip()
def src(t):
    for pat in [r'(?:🗞️?|📰)\s*\|?\s*:?\s*@([\w\.]{4,30})', r'(?:🗞️?|📰)\s*\|?\s*:?\s*([A-ZÀ-Ú][a-zà-ú]+(?: [A-ZÀ-Ú][a-zà-ú]+){1,2})',
                r'(?:[Ss]egundo (?:o |a )?(?:jornalista |setorista |repórter )|[Vv]ia:? @|[Ii]nforma @)@?([A-ZÀ-Ú][a-zà-ú]+(?: [A-ZÀ-Ú][a-zà-ú]+){1,2}|[\w\.]{4,30})']:
        m=re.search(pat,t)
        if m and m.group(1).lower() not in BAD: return m.group(1).strip('.')
    return ''
def ddate(d):
    """aceita 'dd/mm/yyyy hh:mm' ou ISO e devolve 'dd/mm/yyyy hh:mm'"""
    m=re.match(r'(\d{4})-(\d\d)-(\d\d)[T ](\d\d:\d\d)',d or '')
    return f"{m[3]}/{m[2]}/{m[1]} {m[4]}" if m else (d or '')
def prep(files):
    s=load();seen=set(s['seen']);rows={};keys=set();stt=collections.Counter()
    for f in files:
        for it in json.load(open(f)):
            stt['bruto']+=1;u=it.get('post_url') or ''
            if not u or u in rows: continue
            if h(u) in seen: stt['já visto']+=1;continue
            ch=it.get('channel') or 'Twitter'
            if ch=='YouTube' or 'youtu' in u: stt['youtube']+=1;continue
            t=clean(it.get('text'));k=re.sub(r'[^a-z0-9]','',t.lower())[:140]
            if k in keys: stt['duplicado']+=1;continue
            keys.add(k);tl=t.lower()
            if not(re.search(VERB,tl) and re.search(CLUB,tl) and re.search(POS,tl)): stt['sem cara de mercado']+=1;seen.add(h(u));continue
            rows[u]=dict(url=u,autor=it.get('author') or it.get('username') or '',rede=ch,data=ddate(it.get('date') or it.get('posted_at')),likes=it.get('likes') or 0,text=t)
    c=list(rows.values())
    for i,r in enumerate(c): r['id']=i
    json.dump(c,open(CAND,'w'),ensure_ascii=False)
    s['seen']=sorted(seen);save(s)
    print(dict(stt),'->',len(c),'para classificar',file=sys.stderr)
    for r in c: print(f"{r['id']}|{r['rede'][:2]}|{r['text'][:220]}")
def add(clsfile):
    s=load();c={r['id']:r for r in json.load(open(CAND))};seen=set(s['seen']);n=0
    for line in open(clsfile):
        p=line.strip().split('|')
        if len(p)<2 or not p[0].isdigit(): continue
        r=c[int(p[0])];seen.add(h(r['url']))
        if p[1]!='R' or len(p)<3: continue
        movs=[m.split('>') for m in p[2].split(';') if m.count('>')==3]
        if not any(f in A or t in A for _,f,t,_ in movs): continue
        s['posts'].append(dict(u=r['url'],rede=r['rede'],autor=r['autor'],data=r['data'],likes=r['likes'],fonte=src(r['text']),movs=movs));n+=1
    s['seen']=sorted(seen);save(s);print(n,'posts de rumor adicionados;',len(s['posts']),'no total')
def dk(d):
    try: dd,mm,rest=d.split('/');y,hh=rest.split(' ');return f"{y}-{mm}-{dd}T{hh}"
    except: return d
def build():
    s=load();posts=s['posts'];R=collections.defaultdict(list)
    for i,p in enumerate(posts):
        for pl,fr,to,st in p['movs']:
            if fr in A or to in A: R[(pl,to)].append(dict(id=i,fr=fr,st=st))
    rum=[]
    for (pl,to),L in R.items():
        L.sort(key=lambda x:dk(posts[x['id']]['data']))
        pos=[x for x in L if x['st']!='X']
        best=max(pos,key=lambda x:ORDK[x['st']])['st'] if pos else 'X'
        if L[-1]['st']=='X': best='X'
        fr=collections.Counter(x['fr'] for x in L).most_common(1)[0][0]
        fontes=collections.Counter(posts[x['id']]['fonte'] for x in L if posts[x['id']]['fonte'])
        rum.append(dict(jogador=pl,origem=fr,destino=to,estagio=ST[best],n=len(L),fontes=[f for f,_ in fontes.most_common(2)],ids=[x['id'] for x in L]))
    P=collections.defaultdict(list)
    for r in rum:
        if r['jogador']!='?': P[r['jogador']].append(r)
    out=[]
    for pl,L in P.items():
        dest=[x for x in L if x['destino']!='?'] or L
        dest.sort(key=lambda x:(ORD[x['estagio']],x['n']),reverse=True)
        main=dest[0];ids=sorted({i for x in L for i in x['ids']});ps=[posts[i] for i in ids]
        srcs=collections.Counter(f for x in L for f in x['fontes'])
        items=sorted([dict(url=p['u'],rede=p['rede'],autor=p['autor'],data=dk(p['data']),likes=p['likes']) for p in ps],key=lambda x:x['data'],reverse=True)
        movs=collections.defaultdict(set);stg={}
        for i in ids:
            for m in posts[i]['movs']:
                if m[0]==pl: movs[i].add(m[2]);stg[(i,m[2])]=ST[m[3]]
        stage_of={x['destino']:x['estagio'] for x in L}
        npl=lambda i:len({m[0] for m in posts[i]['movs']})
        def ranked(d):
            RANK={'Twitter':2,'Instagram':1}
            pool=[i for i in ids if posts[i]['rede'] in RANK and d in movs[i]]
            ok=lambda i:stg.get((i,d))==stage_of.get(d)
            pool.sort(key=lambda i:(ok(i) and npl(i)==1 and movs[i]=={d},ok(i),npl(i)==1,movs[i]=={d},RANK[posts[i]['rede']],posts[i]['likes'] or 0),reverse=True)
            return [posts[i]['u'] for i in pool][:6]
        embeds={x['destino']:ranked(x['destino']) for x in dest};embeds={k:v for k,v in embeds.items() if v}
        emb=embeds.get(main['destino'],[])
        if not emb: continue
        out.append(dict(jogador=pl,origem=main['origem'],destino=main['destino'],estagio=main['estagio'],
          outros=[dict(clube=x['destino'],estagio=x['estagio']) for x in dest[1:] if x['destino']!='?'],
          fontes=len({p['autor'] for p in ps}),fonte_original=(srcs.most_common(1)[0][0] if srcs else ''),
          primeira=min(i['data'] for i in items),ultima=max(i['data'] for i in items),embed=emb,embeds=embeds,posts=items))
    out.sort(key=lambda x:(x['ultima'][:10],x['fontes']),reverse=True)
    now=dt.datetime.now(dt.timezone(dt.timedelta(hours=-3)));ini=min(x['primeira'] for x in out)[:10]
    json.dump(dict(atualizado=now.strftime('%Y-%m-%dT%H:%M'),periodo=f"{ini[8:10]}/{ini[5:7]} a {now.strftime('%d/%m')}",jogadores=out),
              open(os.path.join(ROOT,'public','data.json'),'w'),ensure_ascii=False)
    print(len(out),'jogadores',dict(collections.Counter(x['estagio'] for x in out)))
if __name__=='__main__':
    cmd=sys.argv[1]
    {'prep':lambda:prep(sys.argv[2:]),'add':lambda:add(sys.argv[2]),'build':build}[cmd]()
