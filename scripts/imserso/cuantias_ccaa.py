# Cuantía media de las prestaciones económicas por CCAA, tipo y grado (hojas 8Cuantía…_CCAA del informe del IMSERSO).
# Entrada: work/imserso/largo/8Cuantía*.csv (extrae_hojas.py). Salida: work/imserso/imserso_cuantias_CCAA.csv,
# mismo formato que el fichero del repositorio: mes;tipo_prestacion;ambito;grado;cuantia_media_eur;coef_variacion
# La columna de cada grado se localiza por la cabecera «Media», no por posición.
import csv,os,re
here=os.path.dirname(os.path.abspath(__file__))
L=os.environ.get('IMSERSO_LARGO',os.path.join(here,'largo')); SAL=os.environ.get('IMSERSO_SALIDA',here)
TIP=[('8CuantíaPEC_CCAA','PE cuidados entorno familiar'),('8CuantíaAP_CCAA','PE asistencia personal'),('8CuantíaPEVsad_CCAA','PEVS ayuda a domicilio'),
     ('8CuantíaPEVsar_CCAA','PEVS atención residencial'),('8CuantíaPEVcd_CCAA','PEVS centros de día/noche'),('8CuantíaPEVpapd_CCAA','PEVS promoción autonomía (PAPD)'),
     ('8CuantíaPEVteleasist_CCAA','PEVS teleasistencia')]
import math
r2=lambda v:math.floor(v*100+0.5)/100   # redondeo a 2 decimales, mitad hacia arriba (como la serie original)
def num(v):
    try: return float(v)
    except: return None
out={}
for h,t in TIP:
    for r in csv.DictReader(open(os.path.join(L,h+'.csv'),encoding='utf-8'),delimiter=';'):
        e=r['etiqueta'].lower(); g=re.match(r'grado (iii|ii|i) \|',e)
        if not g: continue
        gr='Grado '+g.group(1).upper(); k=(r['mes'],t,r['ambito'],gr); o=out.setdefault(k,['',''])
        v=num(r['valor'])
        if 'media' in e: o[0]='' if v is None else f'{r2(v):g}'
        elif 'coeficiente' in e: o[1]='' if v is None else f'{r2(v):g}'
with open(os.path.join(SAL,'imserso_cuantias_CCAA.csv'),'w',newline='',encoding='utf-8') as f:
    w=csv.writer(f,delimiter=';'); w.writerow(['mes','tipo_prestacion','ambito','grado','cuantia_media_eur','coef_variacion'])
    for k in sorted(out): w.writerow(list(k)+out[k])
print(len(out))
