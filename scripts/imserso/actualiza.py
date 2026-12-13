# Actualización de las series del IMSERSO por CCAA (bloque VIII del dashboard). La ejecuta la GitHub Action imserso.yml.
# 1. Localiza en imserso.es los informes mensuales estsisaad_AAAAMMDD.xlsx (página «Estadística mensual», «Histórico de
#    informes publicados» y páginas de cada año).
# 2. Decide qué meses procesar comparando con imserso/ESTADO.json (url, tamaño y sha256 de cada informe ya procesado):
#    - informe que no está en ESTADO.json → «nuevo»
#    - informe cuya URL ha cambiado (el IMSERSO lo ha vuelto a subir) → «corregido»
#    - los tres informes más recientes se descargan siempre y, si cambia su sha256, también → «corregido»
# 3. Descarga esos informes a una carpeta temporal, los procesa con extrae_hojas.py, indicadores_ccaa.py y cuantias_ccaa.py
#    y sustituye las filas de esos meses en imserso_indicadores_CCAA.csv e imserso_cuantias_CCAA.csv. Los Excel se descartan:
#    el repositorio solo guarda los datos trabajados.
# 4. Actualiza imserso/ESTADO.json, añade una línea a imserso/BITACORA_IMSERSO.md y deja el mensaje de commit en
#    imserso/commit.txt (vacío si no hay cambios).
import os,re,sys,csv,json,time,glob,hashlib,shutil,tempfile,subprocess,datetime,urllib.request
here=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.abspath(os.path.join(here,'..','..'))
EST=os.path.join(ROOT,'imserso','ESTADO.json'); BIT=os.path.join(ROOT,'imserso','BITACORA_IMSERSO.md'); MSG=os.path.join(ROOT,'imserso','commit.txt')
SERIES={'imserso_indicadores_CCAA.csv':4,'imserso_cuantias_CCAA.csv':4}   # fichero → nº de columnas clave (la 1.ª es el mes)
BASE='https://imserso.es'; DESDE='estsisaad_20230101.xlsx'; RECIENTES=3
PAG=['/el-imserso/documentacion/estadisticas/sistema-autonomia-atencion-dependencia-saad/estadisticas-mensual',
     '/el-imserso/documentacion/estadisticas/sistema-autonomia-atencion-dependencia-saad/estadisticas-mensual/historico-informes-publicados']
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'}
MES=['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic']
def get(u,binario=False):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE+u if u.startswith('/') else u,headers=UA),timeout=90) as r:
                b=r.read(); return b if binario else b.decode('utf-8','replace')
        except Exception as e:
            err=e; time.sleep(5*(k+1))
    raise err
def nombre(n):
    # El IMSERSO usa a veces 7 cifras (estsisaad_2023331.xlsx = 31-mar-2023): se normaliza a AAAAMMDD.
    d=re.search(r'_(\d{7,8})\.',n).group(1)
    if len(d)==7: d=d[:4]+'0'+d[4:]
    return f'estsisaad_{d}.xlsx'
def enlaces():
    pat=r'(/documents/20123/\d+/(estsisaad_\d{7,8}\.xlsx)/[0-9a-f-]+)'; enl={}; anos=set()
    for p in PAG:
        t=get(p); enl.update({nombre(m.group(2)):m.group(1) for m in re.finditer(pat,t)})
        anos|=set(re.findall(r'href="(?:https://imserso\.es)?((?:/en)?/-/20\d\d(?:-\d+)?)"',t))
    for a in sorted(anos): enl.update({nombre(m.group(2)):m.group(1) for m in re.finditer(pat,get(a))})
    if not enl: sys.exit('No se ha encontrado ningún enlace a estsisaad en imserso.es')
    return {n:u for n,u in enl.items() if n>=DESDE}
def corte(n):
    d=re.search(r'_(\d{8})',n).group(1); return f'{int(d[6:])}-{MES[int(d[4:6])-1]}-{d[2:4]}'
def mes(n):
    d=re.search(r'_(\d{8})',n).group(1); return d[:4]+'-'+d[4:6]
def main():
    inicial=not os.path.exists(EST)
    est={} if inicial else json.load(open(EST,encoding='utf-8'))
    enl=enlaces(); recientes=sorted(enl)[-RECIENTES:]
    tmp=tempfile.mkdtemp(prefix='imserso_'); xl=os.path.join(tmp,'xlsx'); os.makedirs(xl)
    proc={}   # nombre → motivo
    for n in sorted(enl):
        e=est.get(n)
        if e is None: motivo='nuevo'
        elif e['url']!=enl[n]: motivo='corregido'
        elif n in recientes: motivo='comprobar'
        else: continue
        b=get(enl[n],binario=True)
        if not b.startswith(b'PK'): sys.exit('Respuesta no válida para '+n)
        h=hashlib.sha256(b).hexdigest()
        if motivo=='comprobar':
            if h==e['sha256']: continue
            motivo='corregido'
        open(os.path.join(xl,n),'wb').write(b); proc[n]=motivo
        est[n]={'url':enl[n],'bytes':len(b),'sha256':h,'procesado':datetime.date.today().isoformat()}
    if not proc:
        open(MSG,'w').write(''); print(f'Enlaces encontrados: {len(enl)} · sin informes nuevos ni corregidos'); return
    env=dict(os.environ,IMSERSO_XLSX=xl,IMSERSO_LARGO=os.path.join(tmp,'largo'),IMSERSO_SALIDA=tmp)
    for s in ('extrae_hojas.py','indicadores_ccaa.py','cuantias_ccaa.py'):
        subprocess.run([sys.executable,os.path.join(here,s)],env=env,check=True,stdout=subprocess.DEVNULL)
    meses={mes(n) for n in proc}
    for f,k in SERIES.items():
        nuevo=list(csv.reader(open(os.path.join(tmp,f),encoding='utf-8'),delimiter=';'))
        dst=os.path.join(ROOT,f)
        viejo=list(csv.reader(open(dst,encoding='utf-8'),delimiter=';')) if os.path.exists(dst) else [nuevo[0]]
        if viejo[0]!=nuevo[0]: sys.exit(f'{f}: la cabecera ha cambiado ({viejo[0]} → {nuevo[0]})')
        filas=[r for r in viejo[1:] if r[0] not in meses]+nuevo[1:]
        filas.sort(key=lambda r:r[:k])
        with open(dst,'w',newline='',encoding='utf-8') as o:
            w=csv.writer(o,delimiter=';'); w.writerow(nuevo[0]); w.writerows(filas)
        print(f,len(viejo)-1,'->',len(filas),'filas')
    shutil.rmtree(tmp,ignore_errors=True)
    json.dump(dict(sorted(est.items())),open(EST,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    nu=[n for n,m in proc.items() if m=='nuevo']; co=[n for n,m in proc.items() if m=='corregido']
    partes=([f"nuevos: {', '.join(f'{n} (corte {corte(n)})' for n in nu)}"] if nu else [])+([f"corregidos: {', '.join(f'{n} (corte {corte(n)})' for n in co)}"] if co else [])
    if inicial:
        linea=(f"- {datetime.date.today().isoformat()} — Inicialización sin Excel en el repositorio: {len(proc)} informes procesados "
               f"({corte(min(proc))} a {corte(max(proc))}) y series recalculadas. Desde ahora solo se procesan los informes nuevos o corregidos.")
        open(BIT,'a',encoding='utf-8').write(linea+'\n')
        open(MSG,'w',encoding='utf-8').write(f'IMSERSO: inicialización de ESTADO.json y series por CCAA ({len(proc)} informes)')
        print(linea); return
    linea=f"- {datetime.date.today().isoformat()} — {' · '.join(partes)} · series actualizadas para {', '.join(sorted(meses))}. Último informe: {sorted(enl)[-1]}"
    open(BIT,'a',encoding='utf-8').write(linea+'\n')
    tipo='informe nuevo' if nu and not co else 'informe corregido' if co and not nu else 'informes nuevos y corregidos'
    open(MSG,'w',encoding='utf-8').write(f'IMSERSO: {tipo} ({", ".join(sorted(meses))}), series por CCAA actualizadas')
    print(linea)
if __name__=='__main__': main()
