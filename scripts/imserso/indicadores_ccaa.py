# Construye los indicadores comparables por CCAA (bloque VIII del dashboard) a partir de work/imserso/largo/*.csv
# (salida de extrae_hojas.py). Las columnas se localizan por su etiqueta de cabecera, no por posición.
# Salida: work/imserso/imserso_indicadores_CCAA.csv  (mes;indicador;categoria;ambito;valor)
import csv,os,re,collections as C
here=os.path.dirname(os.path.abspath(__file__))
L=os.environ.get('IMSERSO_LARGO',os.path.join(here,'largo')); SAL=os.environ.get('IMSERSO_SALIDA',here)
def leer(h):
    D=C.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(L,h+'.csv'),encoding='utf-8'),delimiter=';'):
        e=re.sub(r'-\s*','',r['etiqueta']).lower()
        try: v=float(r['valor'])
        except: continue
        D[(r['mes'],r['ambito'])].append((int(r['col']),e,v))
    return D
OUT=[]
PCT={'cuid_edad','cuid_parent','sol_pob','sol_ppd','resol_sol','grado_dist','pia_pob','pia_ppd','prest_tipo','efectiva'}
def put(m,a,ind,cat,v):
    # Antes de mayo de 2026 el IMSERSO publica «Ceuta y Melilla» juntas: las filas sueltas de Ceuta o Melilla de esas
    # hojas son tablas auxiliares y se descartan (salvo en tiempos, donde siempre van por separado).
    if v is None: return
    if a in ('Ceuta','Melilla') and m<'2026-05' and ind!='tiempo': return
    if ind in PCT and not (0<=v<=100): return
    OUT.append((m,ind,cat,a,round(v,4)))
def pick(cs,*keys,last=None):
    for j,e,v in cs:
        if all(k in e for k in keys) and (last is None or e.endswith(last)): return v
    return None
# I · Solicitudes en relación a la población
for (m,a),cs in leer('22solcasaadpot').items():
    s=[x for x in cs if 'solicitudes' in x[1]]
    put(m,a,'sol_pob','',pick(s,'pobl. ccaa')); put(m,a,'sol_ppd','',pick(s,'pot. dep.'))
# II · Resoluciones de grado
for (m,a),cs in leer('31dictsaad').items():
    put(m,a,'resol_sol','',pick(cs,'resoluciones de grado','sobre solicitudes'))
    for cat,k in [('Grado III','grado iii |'),('Grado II','grado ii |'),('Grado I','grado i |'),('Sin grado','sin grado |'),('Con derecho a prestación','total personas beneficiarias')]:
        put(m,a,'grado_dist',cat,pick(cs,k,'sobre resoluciones'))
# III · PIA en relación a la población
for (m,a),cs in leer('42pbpcasaadpot').items():
    p=[x for x in cs if 'resolución de pia' in x[1]]
    put(m,a,'pia_pob','',pick(p,'pobl. ccaa')); put(m,a,'pia_ppd','',pick(p,'pot. dep.'))
# III · Estructura de las prestaciones y ratio por persona
TIP=[('Prevención y promoción de la autonomía','prevención'),('Teleasistencia','teleasistencia'),('Ayuda a domicilio','ayuda a domicilio'),
     ('Centros de día/noche','centros de día'),('Atención residencial','atención residencial'),('PE vinculada al servicio','vinculada'),
     ('PE cuidados en el entorno familiar','cuidados familiares'),('PE asistencia personal','asist. personal')]
for (m,a),cs in leer('41benpresaad').items():
    for cat,k in TIP: put(m,a,'prest_tipo',cat,pick(cs,k,last='| %'))
    put(m,a,'ratio_prest','',pick(cs,'ratio'))
# III · Prestación efectiva
for (m,a),cs in leer('12BenefEfect').items():
    put(m,a,'efectiva','',pick(cs,'prestación efectiva','sobre personas con resol'))
# V · Intensidad de la ayuda a domicilio
for (m,a),cs in leer('7IntensidadCCAA').items():
    for cat,k in [('Grado I','grado i |'),('Grado II','grado ii |'),('Grado III','grado iii |')]:
        put(m,a,'intensidad',cat,pick(cs,k,'media'))
# VII · Tiempos medios de resolución (las tres primeras columnas «Tiempo medio (días)», en este orden)
for (m,a),cs in leer('9TiempoEspera').items():
    t=sorted((j,v) for j,e,v in cs if e.endswith('tiempo medio (días)'))[:3]
    for (j,v),cat in zip(t,['Solicitud → resolución de grado','Resolución de grado → prestación','Solicitud → prestación']): put(m,a,'tiempo',cat,v)
# VII · Pendientes 6 meses o más sin motivo de exclusión, por cada 1.000 solicitudes
for (m,a),cs in leer('10pend').items():
    sol=pick(cs,'solicitudes | nº')
    if not sol: continue
    for cat,ks in [('Pendientes de resolución de grado',('solicitantes pendientes','| nº')),('Pendientes de resolución de PIA',('con derecho pendientes','| nº')),('Total pendientes',('grado o pendientes','| nº'))]:
        v=pick(cs,*ks); put(m,a,'pendientes',cat,None if v is None else 1000*v/sol)
# IV · Persona cuidadora: distribución por edad y por parentesco (% sobre el total de personas cuidadoras)
for (m,a),cs in leer('62bperfcuidadorCCAA').items():
    for cat in ['De 16 a 49 años','De 50 a 66 años','De 67 a 79 años','De 80 a 89 años','90 años o más']: put(m,a,'cuid_edad',cat,pick(cs,cat.lower()+' |'))
for (m,a),cs in leer('63cperfcuidadorCCAA').items():
    for cat in ['Hijo/a','Madre','Cónyuge','Hermano/a','Padre','Yerno/Nuera','Nieto/a','Compañero/a','Otros']: put(m,a,'cuid_parent',cat,pick(cs,cat.lower()+' |'))
OUT.sort()
with open(os.path.join(SAL,'imserso_indicadores_CCAA.csv'),'w',newline='',encoding='utf-8') as f:
    w=csv.writer(f,delimiter=';'); w.writerow(['mes','indicador','categoria','ambito','valor']); w.writerows(OUT)
cnt=C.Counter((o[1],o[2]) for o in OUT); ms=C.defaultdict(set)
for o in OUT: ms[(o[1],o[2])].add(o[0])
for k in sorted(cnt): print(k,cnt[k],len(ms[k]),'meses')
