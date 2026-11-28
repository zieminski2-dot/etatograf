import json,re,sys,zipfile,urllib.request,concurrent.futures,traceback
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as E
from pypdf import PdfReader
from bs4 import BeautifulSoup
import xlrd
sources=json.loads(Path('_portal/etatograf/history/layoff-sources.json').read_text())['years']
def inspect(item):
 y,url=item
 try:
  request=urllib.request.Request(url,headers={'User-Agent':'Etatograf.pl research (public MRPiPS archive)'})
  with urllib.request.urlopen(request,timeout=80) as r: b=r.read()
  cache=Path('/tmp/spr1');cache.mkdir(exist_ok=True);(cache/(y+'.zip')).write_bytes(b)
  z=zipfile.ZipFile(BytesIO(b));out={'files':z.namelist()}
  for n in z.namelist():
   name=n.lower()
   if name.endswith('.pdf') and 'opis' not in name:
    try:
     pdf=PdfReader(BytesIO(z.read(n)))
     for page in pdf.pages:
      t=' '.join((page.extract_text() or '').split())
      if any(w in t.lower() for w in ['zgłoszenia zwolnień','zgłoszeń zwolnień','zgłoszenia zwolnien','zgłoszenia zwolnie','zwolnienia grupowe','zwolnień grupowych']):
       k=t.lower().find('zwolnie');out['form']=t[max(0,k-250):k+1750];break
    except Exception as e: out['pdf_error']=str(e)
   elif name.endswith('.xlsx'):
    wb=zipfile.ZipFile(BytesIO(z.read(n))); strs=[''.join(v.itertext()) for v in E.fromstring(wb.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in wb.namelist() else []
    ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    for key in ('xl/worksheets/sheet1.xml',):
     with wb.open(key) as s:
      rows=(row for _,row in E.iterparse(s,events=('end',)) if row.tag.endswith('}row'))
      h=[strs[int(c.findtext('{*}v'))] if c.get('t')=='s' else c.findtext('{*}v') for c in next(rows)]
      out['header']=h[:12];out['d4']=[c for c in h if c and re.match(r'D[345]W0*1R0*[1-9]$',c,flags=re.I)]
   elif name.endswith('.xls'):
    sh=xlrd.open_workbook(file_contents=z.read(n),on_demand=True).sheet_by_index(0)
    out['header']=sh.row_values(0)[:12];out['d4']=[c for c in sh.row_values(0) if re.match(r'D[345]W0*1R0*[1-9]$',str(c),flags=re.I)];del sh
  return (y,out)
 except Exception as e: return (y,{'error':str(e)})
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 data=dict(pool.map(inspect,sources.items()))
Path('_portal/etatograf/history/archive-audit.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
