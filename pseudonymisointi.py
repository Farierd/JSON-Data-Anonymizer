import json, secrets, os, tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
from openpyxl import load_workbook


def load_key(path):
    mapping=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(mapping,dict) or any(not isinstance(v,str) for v in mapping.values()) or len(set(mapping.values()))!=len(mapping):
        raise ValueError('Virheellinen palautustiedosto.')
    return mapping

def save_key(path,mapping):
    Path(path).write_text(json.dumps(mapping,ensure_ascii=False,indent=2),encoding='utf-8')

def field_label(path):
    return '$' + ''.join('[]' if k is None else '['+json.dumps(k,ensure_ascii=False)+']' for k in path)

def discover_json(data):
    names=set()
    def visit(v,path=()):
        if isinstance(v,dict):
            for k,x in v.items(): visit(x,path+(k,))
        elif isinstance(v,list):
            for x in v: visit(x,path+(None,))
        else: names.add(field_label(path))
    visit(data)
    return names

def transform(source,target,fields,mapping,restore):
    reverse={v:(json.loads(k)[1] if isinstance(json.loads(k),list) else json.loads(k)) for k,v in mapping.items()}
    def change(v, prefix="P_"):
        if restore: return reverse.get(v,v) if isinstance(v,str) else v
        if v is None or isinstance(v,(dict,list)): return v
        k=json.dumps([prefix,v],ensure_ascii=False,sort_keys=True)
        if k not in mapping:
            token=prefix+str(secrets.randbelow(10**12)).zfill(12)
            while token in reverse: token=prefix+str(secrets.randbelow(10**12)).zfill(12)
            mapping[k]=token; reverse[token]=v
        return mapping[k]
    def walk(v,path=()):
        if isinstance(v,dict): return {k:walk(x,path+(k,)) for k,x in v.items()}
        if isinstance(v,list): return [walk(x,path+(None,)) for x in v]
        prefix=fields.get(field_label(path))
        return change(v,prefix) if prefix is not None or restore else v
    if Path(source).suffix.lower()=='.json':
        data=walk(json.loads(Path(source).read_text(encoding='utf-8-sig')))
        Path(target).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    else:
        wb=load_workbook(source)
        for ws in wb.worksheets:
            for row in ws.iter_rows(min_row=2):
                for c in row:
                    if c.data_type=='f': continue
                    if restore or str(ws.cell(1,c.column).value) in fields:
                        if c.value is not None:
                            if not isinstance(c.value,(str,int,float,bool)): raise ValueError('Valitussa sarakkeessa on tukematon tietotyyppi (esim. päivämäärä).')
                            c.value=change(c.value,fields.get(str(ws.cell(1,c.column).value),"P_"))
                            if isinstance(c.value,str): c.data_type='s'
        wb.save(target)


def choose_fields(names):
    win=tk.Toplevel(root);win.title('Kentät ja tunnistesanat');win.geometry('900x560')
    tk.Label(win,text='Valitse kentät ja kirjoita haluamasi tunnistesanat.').pack(pady=10)
    tk.Label(win,text='Esimerkki: Etunimi → Nimi, Sähköposti → Sposti').pack()
    frame=tk.Frame(win);frame.pack(fill='both',expand=True,padx=12,pady=8)
    canvas=tk.Canvas(frame);scroll=tk.Scrollbar(frame,command=canvas.yview)
    scroll.pack(side='right',fill='y');canvas.pack(side='left',fill='both',expand=True)
    canvas.configure(yscrollcommand=scroll.set)
    inner=tk.Frame(canvas);canvas.create_window((0,0),window=inner,anchor='nw')
    inner.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')))
    rows=[];result={}
    for i,name in enumerate(names):
        selected=tk.BooleanVar();prefix=tk.StringVar(value='Data')
        tk.Checkbutton(inner,text=name,variable=selected).grid(row=i,column=0,sticky='w')
        tk.Entry(inner,textvariable=prefix,width=25).grid(row=i,column=1,padx=8,pady=3)
        rows.append((name,selected,prefix))
    def accept():
        chosen={n:p.get().strip() for n,v,p in rows if v.get()}
        if not chosen or any(not p or len(p)>64 or not p[0].isalpha() or not all(c.isalnum() or c=='_' for c in p) for p in chosen.values()):
            messagebox.showerror('Tarkista kentät','Valitse kenttä. Tunnisteen tulee alkaa kirjaimella ja sisältää vain kirjaimia, numeroita tai alaviivoja (enintään 64 merkkiä).',parent=win);return
        result.update(chosen);win.destroy()
    tk.Button(win,text='Hyväksy',command=accept).pack(pady=8)
    win.transient(root);win.grab_set();root.wait_window(win)
    return result


def run(restore=False):
    try:
        src=filedialog.askopenfilename(filetypes=[('JSON / Excel','*.json *.xlsx')]);
        if not src:return
        ext=Path(src).suffix.lower()
        if ext not in ('.json','.xlsx'): raise ValueError('Valitse JSON tai XLSX.')
        fields={}
        if not restore:
            if ext=='.json':
                names=discover_json(json.loads(Path(src).read_text(encoding='utf-8-sig')))
            else:
                wb=load_workbook(src,read_only=True)
                names={str(c.value) for ws in wb.worksheets for row in ws.iter_rows(min_row=1,max_row=1) for c in row if c.value is not None}
                wb.close()
            if not names: raise ValueError('Aineistossa ei ole käsiteltäviä kenttiä.')
            fields=choose_fields(sorted(names))
            if not fields:return
        existing=restore or messagebox.askyesno('Avain','Käytetäänkö olemassa olevaa palautustiedostoa?')
        key=(filedialog.askopenfilename(filetypes=[('Palautustiedosto','*.json')]) if existing else filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('Palautustiedosto','*.json')]))
        if not key:return
        if not existing and not messagebox.askyesno("Tietoturva", "Palautustiedosto sisältää alkuperäiset tiedot salaamattomina. Jatketaanko?"):return
        mapping=load_key(key) if existing else {}
        target=filedialog.asksaveasfilename(defaultextension=ext,filetypes=[('Tulostiedosto','*'+ext)])
        if not target:return
        if Path(target).suffix.lower()!=ext:raise ValueError('Tulostiedoston tyypin pitää vastata lähtötiedostoa.')
        if len({Path(p).resolve() for p in (src,key,target)})!=3:raise ValueError('Valitse kolme eri tiedostoa.')
        temp=str(Path(target).with_name('.'+secrets.token_hex(8)+ext))
        try:
            transform(src,temp,fields,mapping,restore)
            if not restore:
                kt=key+'.'+secrets.token_hex(8)+'.tmp'
                try:save_key(kt,mapping);os.replace(kt,key)
                finally:
                    if os.path.exists(kt):os.remove(kt)
            os.replace(temp,target)
        finally:
            if os.path.exists(temp):os.remove(temp)
        messagebox.showinfo('Valmis','Tiedosto tallennettu.')
    except Exception as e:messagebox.showerror('Virhe',str(e) or 'Palautustiedoston avaaminen epäonnistui.')

if __name__=='__main__':
    root=tk.Tk();root.title('JSON / Excel – pseudonymisointi');root.geometry('480x240')
    tk.Label(root,text='Paikallinen pseudonymisointi',font=('Arial',18)).pack(pady=20)
    tk.Button(root,text='Satunnaista JSON tai Excel',command=run,width=35).pack(pady=8)
    tk.Button(root,text='Palauta alkuperäiset arvot',command=lambda:run(True),width=35).pack(pady=8)
    tk.Label(root,text='Säilytä salaamaton palautustiedosto erillään.').pack(pady=12)
    root.mainloop()
