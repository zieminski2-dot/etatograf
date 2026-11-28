import json,re,subprocess,tempfile,sys,traceback
sys.path.insert(0,"_portal")
from etatograf.history.spr1_forms import read_form
from etatograf.history.import_layoffs import normalize
from zipfile import ZipFile
from io import BytesIO
from xml.etree import ElementTree as E
from pathlib import Path
results={}
for file in sorted(Path('/tmp/spr1').glob('*.zip')):
 data={}; results[file.stem]=data
 with ZipFile(file) as z:
  try:
   form_schema=read_form(z, lambda t:' '.join(normalize(t).split()))
   data['auto_schema']=form_schema
  except Exception as e:
   data['auto_failure']=str(e)
  for n in z.namelist():
   if 'opis' in n.lower() and file.stem in ('2009','2010','2019','2024'):
    if n.lower().endswith('.docx'):
     d=ZipFile(BytesIO(z.read(n)))
     data['opis']=' '.join(E.fromstring(d.read('word/document.xml')).itertext())[:5500]
    if n.lower().endswith('.pdf'):
     doc=Path('/tmp/description.pdf');doc.write_bytes(z.read(n));data['opis']=subprocess.check_output(['pdftotext','-layout',str(doc),'-']).decode('utf-8','replace')[:5500]
   if n.lower().endswith('.pdf') and 'opis' not in n.lower():
    doc=Path('/tmp/form-spr.pdf');doc.write_bytes(z.read(n))
    t=subprocess.check_output(['pdftotext','-layout',str(doc),'-']).decode('utf-8','replace')
    pages=t.split('\f')
    for d in [1,3,4]:
     for page in pages:
      pat=re.search(rf'DZIA[ŁL]\s+{d}[.\s]+',page,re.I)
      if pat:
       data['d'+str(d)+'_layout']=page[pat.start():pat.start()+6100];break
   if n.lower().endswith('.xlsx'):
    with ZipFile(BytesIO(z.read(n))) as wb:
     ss=[''.join(x.itertext()) for x in E.fromstring(wb.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in wb.namelist() else []
     with wb.open('xl/worksheets/sheet1.xml') as f:
      rows=(el for _,el in E.iterparse(f,events=('end',)) if el.tag.endswith('}row'))
      def cells(row):
       return [(ss[int(c.findtext('{*}v'))] if c.get('t')=='s' else c.findtext('{*}v')) for c in row]
      h=cells(next(rows));r=cells(next(rows));data[n]={'sheets':[x.attrib.get('name') for x in E.fromstring(wb.read('xl/workbook.xml')).findall('.//{*}sheet')],'header':h[:10],'sample':r[:10],'sample2':cells(next(rows))[:10],'cols':[s for s in h if s and re.fullmatch('D4W0*1R0*[1-9]|D4W0*2R0*[1-9]',s,re.I)]}
Path('_portal/etatograf/history/archive-schema-audit.json').write_text(json.dumps(results,ensure_ascii=False))
