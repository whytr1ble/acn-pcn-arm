from service import Service
from domain import *
import sys,tempfile,pathlib,csv,platform,sqlite3
from decimal import Decimal as D
print(platform.system(),platform.machine(),platform.python_version(),'SQLite',sqlite3.sqlite_version)
with tempfile.TemporaryDirectory() as t:
 db=pathlib.Path(t)/'check.sqlite3'
 app=Service(db);app.login('expert','Expert2026')
 rows=app.catalog('acn_rows')
 assert len(rows)==12 and len(app.catalog('aircraft'))==3
 for i in rows:
  r=evaluate(f"59/F/{i['base']}/X/U",i['aircraft_id'],i['mass'],'lb',rows)
  assert i==r['row'] and D(r['delta'])==59-D(i['acn'])
 print('Все 12 строк F/A–D найдены по ключу.')
 for plane,mass,unit,delta,status in [(1,'140000','lb','24.2',PASS),(1,'63502,9318','кг','24.2',PASS),(1,'139999','lb',None,UNKNOWN),(3,'800000','lb','-0.3',FAIL)]:
  r=app.preview(1,plane,mass,unit)
  assert r['delta']==delta and r['status']==status
  print(r['aircraft']['model'],mass,unit,delta,status,r['mpa']);app.save()
 hist=app.history()
 s=app.catalog('sections')[0]
 app.put('sections',dict(s,pcn='59/R/B/X/U'),1)
 assert app.preview(1,1,'140000','lb')['status']==UNKNOWN
 app.put('acn_rows',dict(rows[1],acn='40'),2)
 app.close()
 app=Service(db);app.login('viewer','Viewer2026');assert app.history()==hist
 print('История совпадает после перезапуска и изменения участка и ACN.')
 for f in [lambda:app.export(pathlib.Path(t)/'v.csv'),lambda:app.put('sections',s,1),app.save,lambda:app.set_user('new','admin',1,'password'),lambda:app.preview(1,1,'140000','lb')]:
  try:f()
  except PermissionError:continue
  raise AssertionError('observer')
 print('Наблюдатель: отказ для экспорта, записи, сохранения, выдачи прав и проверки.')
 app.login('expert','Expert2026');out=pathlib.Path(t)/'e.csv';assert app.export(out)==4
 data=list(csv.reader(out.open(encoding='utf-8-sig'),delimiter=';'))
 assert all(len(x)==26 for x in data) and data[-1][10:13]==['34.8','24.2','Да']
 print('CSV: 26 полей, 4 результата, проверены исходные значения.')
 app.close()
