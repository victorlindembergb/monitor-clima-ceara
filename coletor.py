"""Coletor: guarda as médias mensais 1991-2024 de cada município em dados/."""
import json,os,re,time,unicodedata,urllib.request
def slug(n):
    n=''.join(c for c in unicodedata.normalize('NFD',n) if not unicodedata.combining(c)).lower()
    return re.sub('[^a-z]+','-',n)
C=json.load(open('municipios.json',encoding='utf-8'))
primeiros=['Caucaia','Fortaleza','Juazeiro do Norte','Sobral','Crato','Maracanaú','Quixadá','Itapipoca']
ordem=primeiros+[n for n in sorted(C) if n not in primeiros]
os.makedirs('dados',exist_ok=True);feitos=0
for nome in ordem:
    arq=f'dados/{slug(nome)}.json'
    if os.path.exists(arq):continue
    if feitos==8:break
    la,lo=C[nome];g={}
    try:
        for a,z in ((1991,2001),(2002,2012),(2013,2024)):
            url=('https://archive-api.open-meteo.com/v1/archive?models=era5&timezone=America/Fortaleza'
                 f'&latitude={la}&longitude={lo}&start_date={a}-01-01&end_date={z}-12-31'
                 '&daily=temperature_2m_max,temperature_2m_mean,temperature_2m_min')
            with urllib.request.urlopen(url,timeout=90) as r:d=json.load(r)['daily']
            for t,*v in zip(d['time'],d['temperature_2m_max'],d['temperature_2m_mean'],d['temperature_2m_min']):
                if None not in v:g.setdefault(t[:7],[]).append(v)
            time.sleep(40)
    except Exception as e:
        print('Parando por hoje:',nome,type(e).__name__,getattr(e,'code',''));break
    m={k:[round(sum(x[i] for x in l)/len(l),2) for i in range(3)] for k,l in sorted(g.items()) if len(l)>=25}
    if len(m)!=408:print('Incompleto:',nome,len(m));continue
    json.dump({'nome':nome,'m':m},open(arq,'w'),ensure_ascii=False,separators=(',',':'));feitos+=1;print('Salvo:',nome)
print('Municípios salvos:',len(os.listdir('dados')),'de',len(C))
