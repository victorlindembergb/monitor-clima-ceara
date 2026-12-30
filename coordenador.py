"""Coordenador: chama coletores, otimização e supervisão; grava status.json."""
import json,os,sys,time,datetime as dt,urllib.request
hoje=dt.datetime.now(dt.timezone.utc).date()
def get(url):                                  # otimização: até 3 tentativas com espera
    for i in range(3):
        try:
            with urllib.request.urlopen(url,timeout=60) as r:return json.load(r)
        except Exception:
            if i==2:raise
            time.sleep(10*(i+1))
LOC='latitude=-3.736&longitude=-38.653&timezone=America/Fortaleza&daily=temperature_2m_max'
def copernicus():                              # coletor ERA5: só os últimos 20 dias
    d=get(f'https://archive-api.open-meteo.com/v1/archive?{LOC}&models=era5&start_date={hoje-dt.timedelta(20)}&end_date={hoje}')['daily']
    return {a:b for a,b in zip(d['time'],d['temperature_2m_max']) if b is not None}
def previsao():
    d=get(f'https://api.open-meteo.com/v1/forecast?{LOC}&forecast_days=7')['daily']
    return dict(zip(d['time'],d['temperature_2m_max']))
def inmet():                                   # coletor INMET (precisa de token)
    t=os.environ.get('INMET_TOKEN','').strip()
    if not t:return None
    h=get(f'https://apitempo.inmet.gov.br/token/estacao/{hoje-dt.timedelta(20)}/{hoje}/A305/{t}')
    g={}
    for x in h:
        try:g.setdefault(x['DT_MEDICAO'],[]).append(float(x['TEM_MAX']))
        except (TypeError,ValueError,KeyError):pass
    return {d:max(v) for d,v in g.items() if len(v)>=18}
def supervisor():
    linhas=[f'Última verificação: {hoje:%d/%m/%Y}'];erro=False;dados={}
    for nome,fn in (('Copernicus ERA5',copernicus),('Previsão',previsao),('INMET A305',inmet)):
        try:dados[nome]=fn()
        except Exception as e:linhas.append(f'{nome}: falhou ({type(e).__name__}).');erro=erro or nome!='INMET A305';continue
        v=dados[nome]
        if v is None:linhas.append(f'{nome}: sem token, ignorado.')
        elif len(v)<{'Previsão':7}.get(nome,10) or not all(10<=x<=45 for x in v.values() if x is not None):linhas.append(f'{nome}: dados vazios ou fora da faixa.');erro=erro or nome!='INMET A305'
        else:linhas.append(f'{nome}: ok, até {max(v)}.')
    a,b=dados.get('Copernicus ERA5') or {},dados.get('INMET A305') or {}
    comuns=set(a)&set(b)
    if comuns:
        dif=sum(a[d]-b[d] for d in comuns)/len(comuns)
        linhas.append(f'Comparação ERA5 (Caucaia) x INMET (Fortaleza): {dif:+.1f} °C em {len(comuns)} dias.'+(' Atenção: diferença grande.' if abs(dif)>3 else ''))
    os.makedirs('site',exist_ok=True)
    json.dump({'linhas':linhas},open('site/status.json','w'),ensure_ascii=False)
    open('site/index.html','w').write(open('index.html',encoding='utf-8').read()) if os.name!='nt' else None
    print('\n'.join(linhas));return erro
if __name__=='__main__':sys.exit(1 if supervisor() else 0)
