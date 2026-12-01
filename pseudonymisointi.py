import json, secrets, os, tkinter as tk
from tkinter import filedialog, messagebox, ttk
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


class App:
    def __init__(self, root):
        self.root=root; self.rows=[]; self.loaded=''
        root.title('Pseudonymisointi | JSON ja Excel'); root.geometry(f'{min(1050, root.winfo_screenwidth()-60)}x{min(740, root.winfo_screenheight()-100)}'); root.minsize(680,480)
        style=ttk.Style(root); style.theme_use('clam'); style.configure('TButton',padding=7); style.configure('Title.TLabel',font=('Segoe UI',22,'bold')); style.configure('Section.TLabel',font=('Segoe UI',12,'bold'))
        self.mode=tk.StringVar(value='mask'); self.src=tk.StringVar(); self.key=tk.StringVar(); self.target=tk.StringVar(); self.existing=tk.BooleanVar(); self.status=tk.StringVar(value='Valitse ensin aineisto.'); self.count=tk.StringVar()
        main=ttk.Frame(root,padding=20); main.pack(fill='both',expand=True)
        ttk.Label(main,text='Pseudonymisointi',style='Title.TLabel').pack(anchor='w')
        ttk.Label(main,text='Paikallinen JSON- ja Excel-aineistojen käsittely').pack(anchor='w',pady=(0,12))
        modes=ttk.Frame(main); modes.pack(fill='x')
        for text,val in [('Satunnaista data','mask'),('Palauta data','restore')]: ttk.Radiobutton(modes,text=text,value=val,variable=self.mode,command=self.reset).pack(side='left',padx=(0,20))
        files=ttk.LabelFrame(main,text='1  Aineisto ja tiedostot',padding=10); files.pack(fill='x',pady=10); files.columnconfigure(1,weight=1)
        for i,(label,var,cmd) in enumerate([('Lähtötiedosto',self.src,self.pick_source),('Palautustiedosto',self.key,self.pick_key),('Tulostiedosto',self.target,self.pick_target)]):
            ttk.Label(files,text=label).grid(row=i,column=0,sticky='w',padx=(0,12),pady=4); ttk.Entry(files,textvariable=var,state='readonly').grid(row=i,column=1,sticky='ew'); ttk.Button(files,text='Valitse…',command=cmd).grid(row=i,column=2,padx=(8,0))
        self.reuse=ttk.Checkbutton(files,text='Käytä olemassa olevaa palautustiedostoa',variable=self.existing,command=lambda:self.key.set('')); self.reuse.grid(row=3,column=1,sticky='w',pady=4)
        self.fields=ttk.LabelFrame(main,text='2  Kentät ja tunnistesanat',padding=10); self.fields.pack(fill='both',expand=True)
        bar=ttk.Frame(self.fields); bar.pack(fill='x'); ttk.Button(bar,text='Valitse kaikki',command=lambda:self.select_all(True)).pack(side='left'); ttk.Button(bar,text='Poista valinnat',command=lambda:self.select_all(False)).pack(side='left',padx=6); ttk.Label(bar,textvariable=self.count).pack(side='right')
        ttk.Label(self.fields,text='Valitse muutettavat kentät. Tunnistesanan perään lisätään 12 satunnaista numeroa.').pack(anchor='w',pady=6)
        area=ttk.Frame(self.fields); area.pack(fill='both',expand=True)
        self.canvas=tk.Canvas(area,height=120,highlightthickness=0,background='#ffffff'); self.canvas.pack(side='left',fill='both',expand=True)
        scroll=ttk.Scrollbar(area,orient='vertical',command=self.canvas.yview); scroll.pack(side='right',fill='y'); self.canvas.configure(yscrollcommand=scroll.set)
        self.inner=ttk.Frame(self.canvas,padding=6); self.window=self.canvas.create_window((0,0),window=self.inner,anchor='nw'); self.inner.bind('<Configure>',lambda e:self.canvas.configure(scrollregion=self.canvas.bbox('all'))); self.canvas.bind('<Configure>',lambda e:self.canvas.itemconfigure(self.window,width=e.width)); self.inner.columnconfigure(1,weight=1)
        self.canvas.bind('<MouseWheel>',lambda e:self.canvas.yview_scroll(int(-e.delta/120),'units'))
        footer=ttk.Frame(main); footer.pack(side='bottom',fill='x',pady=(12,0),before=self.fields); ttk.Label(footer,text='3  Suorita käsittely',style='Section.TLabel').pack(anchor='w'); ttk.Label(footer,text='Huom: palautustiedosto sisältää alkuperäiset tiedot salaamattomina.',foreground='#9a3412',wraplength=700).pack(anchor='w',pady=5)
        self.go=ttk.Button(footer,text='Satunnaista ja tallenna',command=self.execute); self.go.pack(side='bottom',fill='x',pady=(4,0)); ttk.Label(footer,textvariable=self.status,wraplength=550).pack(anchor='w',fill='x')
        self.render([])
    def reset(self):
        self.src.set(''); self.key.set(''); self.target.set(''); self.loaded=''; self.existing.set(self.mode.get()=='restore'); self.reuse.configure(state='disabled' if self.existing.get() else 'normal'); self.go.configure(text='Palauta ja tallenna' if self.existing.get() else 'Satunnaista ja tallenna'); self.render([]); self.status.set('Valitse ensin aineisto.')
    def render(self,names):
        for w in self.inner.winfo_children(): w.destroy()
        self.rows=[]
        for col,text in enumerate(['Valitse','Kenttä / sarake','Tunnistesana','Esimerkkitunniste']): ttk.Label(self.inner,text=text,font=('Segoe UI',10,'bold')).grid(row=0,column=col,sticky='w',padx=6,pady=5)
        for i,name in enumerate(names,1):
            checked=tk.BooleanVar(); prefix=tk.StringVar(value='Data'); example=tk.StringVar(value='Data123456789012')
            ttk.Checkbutton(self.inner,variable=checked,command=self.update_count).grid(row=i,column=0); ttk.Label(self.inner,text=name,wraplength=370).grid(row=i,column=1,sticky='w',padx=6,pady=4); ttk.Entry(self.inner,textvariable=prefix,width=19).grid(row=i,column=2,padx=6); ttk.Label(self.inner,textvariable=example,wraplength=200).grid(row=i,column=3,sticky='w',padx=6)
            prefix.trace_add('write',lambda *_,p=prefix,x=example:x.set(p.get()+'123456789012')); self.rows.append((name,checked,prefix))
        if not names: ttk.Label(self.inner,text='Palautus ei vaadi kenttävalintoja.' if self.mode.get()=='restore' else 'Kentät ilmestyvät tähän, kun valitset aineiston.').grid(row=1,column=0,columnspan=4,sticky='w',pady=15)
        self.update_count(); self.canvas.yview_moveto(0)
    def update_count(self): self.count.set(f'{sum(v.get() for _,v,_ in self.rows)} / {len(self.rows)} valittu')
    def select_all(self,value):
        for _,v,_ in self.rows:v.set(value)
        self.update_count()
    def pick_source(self):
        p=filedialog.askopenfilename(filetypes=[('JSON / Excel','*.json *.xlsx')]);
        if not p:return
        try:
            ext=Path(p).suffix.lower(); names=set()
            if ext not in ('.json','.xlsx'):raise ValueError('Valitse JSON tai XLSX.')
            if self.mode.get()=='mask':
                if ext=='.json':names=discover_json(json.loads(Path(p).read_text(encoding='utf-8-sig')))
                else:
                    wb=load_workbook(p,read_only=True)
                    try:names={str(c.value) for ws in wb.worksheets for row in ws.iter_rows(min_row=1,max_row=1) for c in row if c.value is not None}
                    finally:wb.close()
                if not names:raise ValueError('Aineistossa ei ole kenttiä.')
            self.src.set(p); self.loaded=p; self.target.set(''); self.render(sorted(names)); self.status.set('Aineisto valittu. Määritä loput tiedostot ja kentät.')
        except Exception as e:messagebox.showerror('Virhe',str(e),parent=self.root)
    def pick_key(self):
        opts=dict(filetypes=[('JSON','*.json')]); p=filedialog.askopenfilename(**opts) if self.existing.get() else filedialog.asksaveasfilename(defaultextension='.json',initialfile='palautus.json',**opts)
        if p:self.key.set(p)
    def pick_target(self):
        if not self.src.get():messagebox.showinfo('Valitse aineisto','Valitse ensin lähtötiedosto.');return
        src=Path(self.src.get()); suffix='_palautettu' if self.mode.get()=='restore' else '_random'; p=filedialog.asksaveasfilename(defaultextension=src.suffix,initialfile=src.stem+suffix+src.suffix,filetypes=[('Tulostiedosto','*'+src.suffix)])
        if p:self.target.set(p)
    def execute(self):
        temp=kt=None
        try:
            src,key,target=self.src.get(),self.key.get(),self.target.get(); restore=self.mode.get()=='restore'
            if not all((src,key,target)):raise ValueError('Valitse kaikki kolme tiedostoa.')
            if len({Path(p).resolve() for p in (src,key,target)})!=3:raise ValueError('Valitse kolme eri tiedostoa.')
            ext=Path(src).suffix.lower()
            if Path(target).suffix.lower()!=ext or Path(key).suffix.lower()!='.json':raise ValueError('Tarkista tiedostopäätteet.')
            fields={n:p.get().strip() for n,v,p in self.rows if v.get()}
            if not restore and (not fields or any(not p or len(p)>64 or not p[0].isalpha() or not all(c.isalnum() or c=='_' for c in p) for p in fields.values())):raise ValueError('Valitse kentät. Tunnistesanan tulee alkaa kirjaimella ja sisältää vain kirjaimia, numeroita tai alaviivoja (enintään 64 merkkiä).')
            if not restore and not messagebox.askyesno('Vahvista','Palautustiedosto sisältää alkuperäiset tiedot salaamattomina. Jatketaanko?',parent=self.root):return
            if Path(target).exists() and not messagebox.askyesno('Korvaa tiedosto','Tulostiedosto on olemassa. Korvataanko se?',parent=self.root):return
            if not self.existing.get() and Path(key).exists() and not messagebox.askyesno('Korvaa palautustiedosto','Vanha palautustiedosto korvataan. Jatketaanko?',parent=self.root):return
            self.status.set('Käsitellään aineistoa…'); self.go.configure(state='disabled'); self.root.update_idletasks()
            mapping=load_key(key) if self.existing.get() else {}; temp=str(Path(target).with_name('.'+secrets.token_hex(8)+ext)); transform(src,temp,fields,mapping,restore)
            if not restore:
                kt=key+'.'+secrets.token_hex(8)+'.tmp'; save_key(kt,mapping); os.replace(kt,key)
            os.replace(temp,target); self.status.set('Valmis – tiedosto tallennettu.'); messagebox.showinfo('Valmis',f'Tiedosto tallennettu:\n{target}',parent=self.root)
        except Exception as e:self.status.set('Käsittely epäonnistui.'); messagebox.showerror('Virhe',str(e),parent=self.root)
        finally:
            for p in (temp,kt):
                if p and os.path.exists(p):os.remove(p)
            self.go.configure(state='normal')

if __name__=='__main__':
    root=tk.Tk(); App(root); root.mainloop()
