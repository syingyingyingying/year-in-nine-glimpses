"""Preview semantic page grouping using real evidence."""
import tkinter as tk
from tkinter import ttk
from PIL import ImageTk
import narrative_layout


class NarrativeDialog:
    def __init__(self,studio):
        self.studio=studio;self.project=studio.project;self.index=studio.i;page=studio.pages[self.index]
        self.win=tk.Toplevel(studio.root);self.win.title('叙事分组 · 照片自己讲故事')
        self.win.transient(studio.root);self.win.grab_set()
        body=ttk.Frame(self.win,padding=12);body.pack()
        left=ttk.Frame(body,padding=8);left.pack(side='left',anchor='n')
        right=ttk.Frame(body,padding=8);right.pack(side='left')
        self.modes={v:k for k,v in narrative_layout.LABELS.items() if k!='ungroup' or page.get('narrative_layout')}
        self.mode=tk.StringVar(value=next(iter(self.modes)));self.hemi=tk.StringVar(value='北半球');self.headline=tk.BooleanVar(value=True)
        for label,variable,values in [('故事的打开方式',self.mode,self.modes),('季节依据',self.hemi,['北半球','南半球'])]:
            ttk.Label(left,text=label).pack(anchor='w')
            ttk.Combobox(left,textvariable=variable,values=list(values),state='readonly',width=28).pack(fill='x',pady=6)
        ttk.Checkbutton(left,text='同时采用对应标题与副标题',variable=self.headline).pack(anchor='w',pady=5)
        ttk.Label(left,text='只按本页真实日期、地点、事件或已审核类别分组。照片、原说明及其余八页保持不变。',wraplength=290).pack(anchor='w',pady=6)
        ttk.Button(left,text='预览故事排版',command=self.preview,style='Accent.TButton').pack(fill='x',pady=5)
        self.confirm=ttk.Button(left,text='确认应用这一页',command=self.apply,state='disabled');self.confirm.pack(fill='x',pady=5)
        self.info=ttk.Label(left,text='',wraplength=280);self.info.pack(anchor='w',pady=8)
        self.piclabel=ttk.Label(right,text='选择一种有依据的分组',anchor='center');self.piclabel.pack()
        self.manifest=None;self.revision=0
        for v in (self.mode,self.hemi,self.headline):v.trace_add('write',lambda *_:self.changed())
    def changed(self):
        self.revision+=1;self.manifest=None;self.confirm.configure(state='disabled')
    def preview(self):
        if self.studio.busy:return
        op=dict(page=self.index+1,mode=self.modes[self.mode.get()],hemisphere='north' if self.hemi.get()=='北半球' else 'south',headline=self.headline.get())
        self.changed();rev=self.revision
        self.studio.start('正在按故事依据分组并真实渲染……',lambda:narrative_layout.preview(self.project,op),lambda result:self.result(result,rev))
    def result(self,result,rev):
        if not self.win.winfo_exists() or self.revision!=rev:return
        m,im,p=result;self.manifest=m;self.im=im;small=im.copy();small.thumbnail((330,530))
        self.image=ImageTk.PhotoImage(small);self.piclabel.configure(image=self.image,text='')
        summary='\n'.join(f"{g['title'] or '普通组'} · {g['count']} 张"+(f" · {g['note']}" if g['note'] else '') for g in m['groups'])
        self.info.configure(text=summary+f"\n照片占比 {m['coverage']:.0%}")
        self.confirm.configure(state='normal')
    def apply(self):
        if self.studio.busy or not self.manifest:return
        m=self.manifest;im=self.im;self.win.destroy()
        self.studio.start('正在验证故事分组并保存……',lambda:narrative_layout.apply(self.project,m),
                          lambda pages:self.studio.quick_applied(pages,self.index,{self.index+1:im},[self.index+1]))
