# Extrae a formato largo las hojas por CCAA de los informes mensuales del IMSERSO (estsisaad_AAAAMMDD.xlsx)
# guardados en inputs/IMSERSO_estsisaad/. Genérico: cualquier hoja con filas por ámbito territorial.
# Salida: work/imserso/largo/<hoja>.csv con columnas mes;hoja;ambito;col;etiqueta;valor
# La etiqueta de cada columna se compone con las filas de cabecera (celdas combinadas rellenadas hacia la derecha).
# Ámbitos normalizados: se quita el asterisco final de las notas y «TOTAL» pasa a «Total Nacional».
# Uso: python3 extrae_hojas.py HOJA1 HOJA2 ...   (si no se indican, usa la lista HOJAS)
import sys,os,glob,re,csv,openpyxl
here=os.path.dirname(os.path.abspath(__file__))
# Rutas: por defecto las de la carpeta de la tarea 38. En el repositorio (GitHub Action) se fijan con variables de entorno.
IN=os.environ.get('IMSERSO_XLSX',os.path.join(here,'..','..','inputs','IMSERSO_estsisaad'))
OUT=os.environ.get('IMSERSO_LARGO',os.path.join(here,'largo')); os.makedirs(OUT,exist_ok=True)
AMB=['Andalucía','Aragón','Asturias, Principado de','Balears, Illes','Canarias','Cantabria','Castilla y León','Castilla - La Mancha',
 'Cataluña','Comunitat Valenciana','Extremadura','Galicia','Madrid, Comunidad de','Murcia, Región de','Navarra, Comunidad Foral de',
 'País Vasco','Rioja, La','Ceuta','Melilla','Ceuta y Melilla','Total Nacional']
HOJAS=['22solcasaadpot','31dictsaad','42pbpcasaadpot','41benpresaad','7IntensidadCCAA','9TiempoEspera','10pend','12BenefEfect',
 '62bperfcuidadorCCAA','63cperfcuidadorCCAA','8CuantíaPEC_CCAA','8CuantíaAP_CCAA','8CuantíaPEVsad_CCAA','8CuantíaPEVsar_CCAA',
 '8CuantíaPEVcd_CCAA','8CuantíaPEVpapd_CCAA','8CuantíaPEVteleasist_CCAA']
norm=lambda v:re.sub(r'\s+',' ',str(v)).strip() if v is not None else ''
def namb(v):
    a=norm(v).rstrip('*').strip()
    return 'Total Nacional' if (a=='TOTAL' or a.upper()=='TOTAL NACIONAL') else a
def tabla(ws):
    R=[list(r) for r in ws.iter_rows(max_row=60,max_col=40,values_only=True)]
    filas=[i for i,r in enumerate(R) if any(namb(c) in AMB for c in r[:3])]
    if not filas: return None,[]
    f0=filas[0]; ca=next(j for j,c in enumerate(R[f0][:3]) if namb(c) in AMB)
    # filas de cabecera: desde la que contiene «ÁMBITO TERRITORIAL» hasta la primera de datos
    h0=next((i for i in range(f0-1,-1,-1) if any('MBITO' in norm(c).upper() for c in R[i])),max(0,f0-3))
    cab=[]
    for i in range(h0,f0):
        r=[norm(c) for c in R[i]]; ff=[];last=''
        for j,c in enumerate(r):
            if j<=ca: ff.append(''); continue
            if c: last=c
            ff.append(last if i<f0-1 else c)   # la última fila de cabecera no se rellena
        cab.append(ff)
    ncol=max(len(r) for r in R)
    et=[' | '.join(dict.fromkeys([c[j] for c in cab if j<len(c) and c[j]])) for j in range(ncol)]
    out=[]
    for i in filas:
        amb=namb(R[i][ca])
        for j in range(ca+1,len(R[i])):
            v=R[i][j]
            if v is None or norm(v)=='' : continue
            out.append((amb,j,et[j] if j<len(et) else '',v))
    return et,out
def main(hojas):
    fs=sorted(glob.glob(os.path.join(IN,'estsisaad_*.xlsx')))
    W={h:csv.writer(open(os.path.join(OUT,h+'.csv'),'w',newline='',encoding='utf-8'),delimiter=';') for h in hojas}
    for w in W.values(): w.writerow(['mes','hoja','ambito','col','etiqueta','valor'])
    for f in fs:
        d=re.search(r'_(\d{8})',f).group(1); mes=d[:4]+'-'+d[4:6]
        wb=openpyxl.load_workbook(f,read_only=True,data_only=True)
        for h in hojas:
            if h not in wb.sheetnames: print(mes,h,'NO EXISTE'); continue
            et,rows=tabla(wb[h])
            for amb,j,e,v in rows: W[h].writerow([mes,h,amb,j,e,v])
        wb.close(); print(mes,'ok',flush=True)
if __name__=='__main__': main(sys.argv[1:] or HOJAS)
