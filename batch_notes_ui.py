"""Batch human-confirmed notes, preview affected photos; never guesses."""
import tkinter as tk
from tkinter import ttk,messagebox
import batch_notes
import date_info
from PIL import ImageTk
import review


class BatchNotesDialog:
    def __init__(self,studio):
        self.studio=studio;self.project=studio.project;self.assets=studio.assets
        self.win=tk.Toplevel(studio.root);self.win.title('一段回忆，批量补备注')
        self.win.transient(studio.root);self.win.grab_set()
        body=ttk.Frame(self.win,padding=12);body.pack()
        left=ttk.Frame(body,padding=7);left.pack(side='left',anchor='n')
        right=ttk.Frame(body,padding=7);right.pack(side='left',anchor='n')
        self.scope=tk.StringVar(value='当前页')
        scope=ttk.Combobox(left,textvariable=self.scope,values=['当前页','全部已选照片','全部可用素材'],state='readonly',width=31);scope.pack(fill='x')
        scope.bind('<<ComboboxSelected>>',self.refresh)
        self.list=tk.Listbox(left,width=52,height=13,selectmode='extended',exportselection=False);self.list.pack(fill='x',pady=5)
        self.list.bind('<<ListboxSelect>>',self.selection)
        ttk.Button(left,text='全选当前列表',command=lambda:(self.list.selection_set(0,'end'),self.selection())).pack(anchor='w')
        self.thumbs=ttk.Frame(left);self.thumbs.pack(fill='x',pady=7)
        self.vars={}
        for name,label in [('date_month','仅知道月份（YYYY-MM）'),('city','共同地点'),('event','共同经历 / 事件'),('tags','共同标签（逗号分隔）')]:
            v=tk.StringVar();self.vars[name]=v
            ttk.Label(right,text=label).pack(anchor='w')
            ttk.Entry(right,textvariable=v,width=35).pack(fill='x',pady=5)
        self.replace=tk.BooleanVar(value=False)
        ttk.Checkbutton(right,text='允许覆盖已有月份/地点/事件（不覆盖精确日期）',variable=self.replace).pack(anchor='w',pady=4)
        ttk.Label(right,text='只填写你确定的共同事实；个人照片说明不被覆盖，标签追加。默认只补空白。',wraplength=300).pack(anchor='w')
        ttk.Button(right,text='预览批量补记',command=self.preview,style='Accent.TButton').pack(fill='x',pady=6)
        self.confirm=ttk.Button(right,text='确认保存备注',command=self.apply,state='disabled');self.confirm.pack(fill='x')
        self.info=tk.Text(right,width=36,height=8,wrap='word',relief='flat');self.info.pack(fill='x',pady=6)
        self.manifest=None;self.revision=0
        for v in [*self.vars.values(),self.replace]:v.trace_add('write',lambda *_:self.changed())
        self.refresh()
    def changed(self):
        self.revision+=1;self.manifest=None;self.confirm.configure(state='disabled')
    def refresh(self,*_):
        self.list.delete(0,'end')
        if self.scope.get()=='当前页':ids=[s['id'] for s in self.studio.pages[self.studio.i]['slots']]
        elif self.scope.get()=='全部已选照片':ids=[s['id'] for p in self.studio.pages for s in p['slots']]
        else:ids=[k for k,a in self.assets.items() if not a.get('exclude')]
        self.ids=ids
        for key in ids:
            a=self.assets[key]
            self.list.insert('end',f"{key} · {date_info.valid_month(a) or '月份待补'} · {a.get('event') or a.get('city') or a['file']}")
        if ids:self.list.selection_set(0)
        self.selection()
    def selection(self,*_):
        self.changed()
        for c in self.thumbs.winfo_children():c.destroy()
        self.pics=[]
        for j,i in enumerate(self.list.curselection()[:6]):
            key=self.ids[i]
            try:
                im=review.load_photo(self.project,self.assets[key]);im.thumbnail((72,72));pic=ImageTk.PhotoImage(im);self.pics.append(pic)
                ttk.Label(self.thumbs,image=pic).grid(row=0,column=j,padx=1)
                ttk.Label(self.thumbs,text=key).grid(row=1,column=j)
            except (OSError,ValueError):continue
    def preview(self):
        if self.studio.busy:return
        ids=[self.ids[i] for i in self.list.curselection()]
        op=dict(ids=ids,changes={k:v.get().strip() for k,v in self.vars.items() if v.get().strip()},replace=self.replace.get())
        self.changed();rev=self.revision
        self.studio.start('正在核对批量备注与已有事实……',lambda:batch_notes.preview(self.project,op),lambda result:self.result(result,rev))
    def result(self,result,rev):
        if not self.win.winfo_exists() or rev!=self.revision:return
        m,_=result;self.manifest=m
        detail=f'选中 {m["selected"]} 张；会修改 {m["changed"]} 张；{len(m["conflicts"])} 项已有事实保留。\n'
        detail+='\n'.join(f"{x['id']}：{', '.join(x['fields'])}" for x in m['updates'][:8])
        self.info.delete('1.0','end');self.info.insert('end',detail)
        self.confirm.configure(state='normal' if m['changed'] else 'disabled')
    def apply(self):
        if self.studio.busy or not self.manifest:return
        m=self.manifest;self.win.destroy()
        def done(result):
            rows,pages=result;self.studio.assets={a['id']:a for a in rows};self.studio.pages=pages;self.studio.refresh(self.studio.i)
            messagebox.showinfo('回忆已补记','九图分配和原始照片未改；现在可以重新查看年度发现。')
        self.studio.start('正在保存已确认的真实备注……',lambda:batch_notes.apply(self.project,m),done)
