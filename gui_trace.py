"""Приёмочная проверка Tk с временной БД. Для снимков требуется Pillow."""
import tkinter as tk
from main import App
from PIL import ImageGrab
import tempfile,platform
from pathlib import Path
from domain import PASS,FAIL,UNKNOWN

def widgets(parent):
    for w in parent.winfo_children():
        yield w
        yield from widgets(w)

with tempfile.TemporaryDirectory() as work:
    root=tk.Tk()
    app=App(root,Path(work)/'test.db')
    app.login_box.insert(0,'expert')
    app.password_box.insert(0,'Expert2026')
    app.signin.invoke()
    root.update()
    print(platform.system(),platform.python_version(),tk.TkVersion)
    for name,i,mass,status in [('04_result',0,'140000',PASS),
                               ('06_fail',2,'800000',FAIL),
                               ('07_missing',0,'139999',UNKNOWN)]:
        app.tabs['new'].invoke()
        app.plane.current(i)
        app.plane.event_generate('<<ComboboxSelected>>')
        root.update()
        app.mass.delete(0,'end')
        app.mass.insert(0,mass)
        app.run_check.invoke()
        root.update()
        view=next(w for w in widgets(root) if isinstance(w,tk.Text))
        body=view.get('1.0','end')
        assert 'R5   '+status in body
        x,y=root.winfo_rootx(),root.winfo_rooty()
        ImageGrab.grab(bbox=(x,y,x+root.winfo_width(),y+root.winfo_height())).save(
            'evidence/screens/'+name+'.png')
        app.save_btn.invoke()
        root.update()
        r=app.service.history()[0]
        assert r['status']==status and all(t in body for t in r['trace'])
        print(r['aircraft']['model'],mass,*r['trace'],sep='\n')
    assert len(app.service.history())==3
    app.close()
    print('GUI OK')
