# Descarga los informes mensuales del IMSERSO (estsisaad_AAAAMMDD.xlsx) que aún no estén en imserso/xlsx/.
# Recorre la página de «Estadística mensual» y la del «Histórico de informes publicados», y de ahí las páginas de cada año.
# Escribe en la salida estándar los ficheros nuevos (uno por línea) y deja la lista en imserso/nuevos.txt.
import os,re,sys,time,urllib.request
BASE='https://imserso.es'
PAG=['/el-imserso/documentacion/estadisticas/sistema-autonomia-atencion-dependencia-saad/estadisticas-mensual',
     '/el-imserso/documentacion/estadisticas/sistema-autonomia-atencion-dependencia-saad/estadisticas-mensual/historico-informes-publicados']
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'}
here=os.path.dirname(os.path.abspath(__file__)); DST=os.path.join(here,'..','..','imserso','xlsx'); os.makedirs(DST,exist_ok=True)
def get(u,binario=False):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE+u if u.startswith('/') else u,headers=UA),timeout=60) as r:
                b=r.read(); return b if binario else b.decode('utf-8','replace')
        except Exception as e:
            err=e; time.sleep(5*(k+1))
    raise err
enl={}; anos=set()
for p in PAG:
    t=get(p)
    for m in re.finditer(r'(/documents/20123/\d+/(estsisaad_\d{8}\.xlsx)/[0-9a-f-]+)',t): enl[m.group(2)]=m.group(1)
    anos|=set(re.findall(r'href="(?:https://imserso\.es)?((?:/en)?/-/20\d\d(?:-\d+)?)"',t))
for a in sorted(anos):
    for m in re.finditer(r'(/documents/20123/\d+/(estsisaad_\d{8}\.xlsx)/[0-9a-f-]+)',get(a)): enl[m.group(2)]=m.group(1)
if not enl: sys.exit('No se ha encontrado ningún enlace a estsisaad en imserso.es')
nuevos=[]
for n in sorted(enl):
    if n<'estsisaad_20230101.xlsx' or os.path.exists(os.path.join(DST,n)): continue
    b=get(enl[n],binario=True)
    if not b.startswith(b'PK'): sys.exit('Respuesta no válida para '+n)
    open(os.path.join(DST,n),'wb').write(b); nuevos.append(n); print(n)
open(os.path.join(here,'..','..','imserso','nuevos.txt'),'w').write('\n'.join(nuevos))
print(f'Enlaces encontrados: {len(enl)} · nuevos: {len(nuevos)}',file=sys.stderr)
