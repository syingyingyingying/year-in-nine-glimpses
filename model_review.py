"""Inspect and correct local model suggestions before approval."""
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import ImageTk
from pathlib import Path
from uuid import uuid4
import copy
import nine
import review
import vision
import local_vision

class ModelReview:
    def __init__(self,parent,project,payload,on_approve):
        self.project=Path(project);self.payload=copy.deepcopy(payload);self.on_approve=on_approve
        vision.validate(self.project,payload)
        self.assets={a['id']:a for a in nine.read(self.project/'assets.json')}
        self.items=self.payload['items'];self.keep={x['id'] for x in self.items if x['labels']!=['unknown']}
        self.current=None;self.win=tk.Toplevel(parent);self.win.title('YING | Local model review');self.win.geometry('930x670');self.win.minsize(800,600)
        self.win.transient(parent)
        outer=ttk.Frame(self.win,padding=14);outer.pack(fill='both',expand=True)
        ttk.Label(outer,text='Review image categories',font=('Microsoft YaHei UI',18,'bold')).pack(anchor='w')
        ttk.Label(outer,text='Suggestions only. Scores are uncalibrated. No recognition of identity, location, date or life events.').pack(anchor='w',pady=4)
        body=ttk.Frame(outer);body.pack(fill='both',expand=True);body.columnconfigure(1,weight=2);body.columnconfigure(2,weight=1);body.rowconfigure(0,weight=1)
        left=ttk.Frame(body);left.grid(row=0,column=0,sticky='nsew',padx=(0,10))
        self.list=tk.Listbox(left,width=30,exportselection=False);bar=ttk.Scrollbar(left,command=self.list.yview);self.list.configure(yscrollcommand=bar.set)
        self.list.pack(side='left',fill='both',expand=True);bar.pack(side='right',fill='y');self.list.bind('<<ListboxSelect>>',self.select)
        mid=ttk.Frame(body);mid.grid(row=0,column=1,sticky='nsew',padx=(0,10))
        self.photo=ttk.Label(mid,anchor='center');self.photo.pack(fill='both',expand=True)
        self.hint=tk.StringVar();ttk.Label(mid,textvariable=self.hint,wraplength=340,justify='left').pack(anchor='w')
        right=ttk.Frame(body);right.grid(row=0,column=2,sticky='nsew')
        self.labels={k:tk.BooleanVar() for k in vision.LABELS}
        for k,v in self.labels.items():ttk.Checkbutton(right,text=k,variable=v).pack(anchor='w',pady=1)
        self.include=tk.BooleanVar();ttk.Checkbutton(right,text='Include this suggestion',variable=self.include).pack(anchor='w',pady=8)
        ttk.Button(right,text='Save edits on this photo',command=self.save_current).pack(fill='x')
        footer=ttk.Frame(outer);footer.pack(fill='x',pady=(10,0))
        self.summary=tk.StringVar();ttk.Label(footer,textvariable=self.summary).pack(side='left')
        ttk.Button(footer,text='Approve selected and replan',command=self.approve).pack(side='right')
        self.list_fill();self.list.selection_set(0);self.select(None)
    def item_label(self,x):
        return ('[+] ' if x['id'] in self.keep else '[-] ')+x['id']+' '+','.join(x['labels'])
    def list_fill(self):
        self.list.delete(0,'end')
        for x in self.items:self.list.insert('end',self.item_label(x))
        self.summary.set(f'{len(self.keep)} / {len(self.items)} selected; unknown is skipped by default.')
    def select(self,_):
        sel=self.list.curselection()
        if not sel:return
        if self.current is not None:
            try:self.capture()
            except ValueError as e:
                messagebox.showerror('Check labels',str(e),parent=self.win)
                self.list.selection_clear(0,'end');self.list.selection_set(self.current);return
        self.current=sel[0];self.list.selection_clear(0,'end');self.list.selection_set(self.current);x=self.items[self.current];a=self.assets[x['id']]
        im=review.load_photo(self.project,a);im.thumbnail((340,420));self.pic=ImageTk.PhotoImage(im);self.photo.configure(image=self.pic)
        ranking=sorted(x.get('scores',{}).items(),key=lambda kv:-kv[1])[:4]
        self.hint.set(a['file']+'\n'+', '.join(f'{k}: {v:.3g}' for k,v in ranking))
        for k,v in self.labels.items():v.set(k in x['labels'])
        self.include.set(x['id'] in self.keep)
    def capture(self):
        if self.current is None:return
        x=self.items[self.current];selected=[k for k,v in self.labels.items() if v.get()]
        if not 1<=len(selected)<=3 or ('unknown' in selected and len(selected)>1):raise ValueError('Choose 1–3 labels; unknown must be alone.')
        if set(selected)!=set(x['labels']):
            x['labels']=selected;x['confidence']=0 if selected==['unknown'] else 1.0;x['manual_edit']=True
        if self.include.get() and x['labels']!=['unknown']:self.keep.add(x['id'])
        else:self.keep.discard(x['id'])
        self.list.delete(self.current);self.list.insert(self.current,self.item_label(x));self.list.selection_set(self.current)
        self.summary.set(f'{len(self.keep)} / {len(self.items)} selected; unknown is skipped by default.')
    def save_current(self):
        try:self.capture()
        except ValueError as e:messagebox.showerror('Check labels',str(e),parent=self.win)
    def approve(self):
        try:self.capture()
        except ValueError as e:return messagebox.showerror('Check labels',str(e),parent=self.win)
        payload=copy.deepcopy(self.payload);payload['items']=[x for x in self.items if x['id'] in self.keep]
        if not payload['items']:return messagebox.showinfo('No accepted labels','Select at least one reviewed category.',parent=self.win)
        if not messagebox.askyesno('Approve visual categories',f"Apply {len(payload['items'])} selected suggestions? This replans nine pages and may replace customized draft titles. The old draft and assets are recoverable; existing exported pictures are untouched.",parent=self.win):return
        try:
            vision.validate(self.project,payload)
            path=self.project/('visual-reviewed-'+uuid4().hex[:12]+'.json')
            review._atomic(path,payload)
        except Exception as e:return messagebox.showerror('Cannot approve',str(e),parent=self.win)
        parent=self.win.master;self.win.destroy()
        if parent.winfo_exists():parent.grab_set()
        self.on_approve(path)
