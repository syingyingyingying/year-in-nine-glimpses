"""Choose and preview whole-report narrative recommendations."""
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import Image,ImageTk
import report_planner


class ReportPlanner:
    def __init__(self,dialog):
        self.dialog=dialog;self.studio=dialog.studio;self.project=dialog.project
        self.plan=report_planner.propose(self.project,dialog.voices[dialog.voice.get()],
            dialog.hemis[dialog.hemi.get()],dialog.focuses[dialog.focus.get()])
        self.win=tk.Toplevel(dialog.win);self.win.title('九角度策划 · 只讲有依据的故事')
        self.win.transient(dialog.win);self.win.grab_set()
        self.win.protocol('WM_DELETE_WINDOW',self.close)
        self.manifest=None;self.images={};self.rev=0
        body=ttk.Frame(self.win,padding=12);body.pack(fill='both',expand=True)
        left=ttk.Frame(body);left.pack(side='left',anchor='n',padx=(0,12))
        right=ttk.Frame(body);right.pack(side='left',anchor='n')
        ttk.Label(left,text=f"{self.plan['matched']}/9 个有证据的不同视角 · {self.plan['photo_count']} 张照片不移动",wraplength=410).pack(anchor='w')
        ttk.Label(left,text='先查看当前与建议，勾选想修改的页；不自动替你覆盖文字。',wraplength=410).pack(anchor='w',pady=5)
        self.choices={}
        for row in self.plan['rows']:
            n=row['page'];v=tk.BooleanVar(value=False);self.choices[n]=v
            text=f"{n:02d}｜{row['proposal']['title']}（本页{len(row['local_ids'])}张依据）" if row['proposal'] else f"{n:02d}｜保留：{row['old']['title']}"
            ttk.Checkbutton(left,text=text,variable=v,command=self.changed,state='normal' if row['proposal'] else 'disabled').pack(anchor='w',pady=1)
        choices=ttk.Frame(left);choices.pack(fill='x',pady=3)
        ttk.Button(choices,text='全选建议页',command=lambda:self.select_all(True)).pack(side='left')
        ttk.Button(choices,text='取消全选',command=lambda:self.select_all(False)).pack(side='left')
        self.list=tk.Listbox(left,height=5,width=46,exportselection=False);self.list.pack(fill='x',pady=4)
        for r in self.plan['rows']:self.list.insert('end',f"{r['page']:02d}  {r['label']}")
        self.list.bind('<<ListboxSelect>>',self.detail)
        self.text=tk.Text(left,height=5,width=47,wrap='word');self.text.pack(fill='x')
        ttk.Button(left,text='预览已勾选的建议',command=self.preview,style='Accent.TButton').pack(fill='x',pady=4)
        self.apply_btn=ttk.Button(left,text='确认应用已预览的页面',command=self.apply,state='disabled');self.apply_btn.pack(fill='x')
        self.preview_label=ttk.Label(right,text='选中建议后可预览成品');self.preview_label.pack()
        self.list.selection_set(0);self.detail()
    def close(self):
        self.win.destroy()
        if self.dialog.win.winfo_exists():self.dialog.win.grab_set()
    def select_all(self,on):
        for row in self.plan['rows']:
            self.choices[row['page']].set(bool(on and row['proposal']))
        self.changed()
    def changed(self):
        self.rev+=1;self.manifest=None;self.images={};self.apply_btn.configure(state='disabled')
        self.preview_label.configure(image='',text='勾选发生变化，请重新预览')
    def detail(self,*_):
        sel=self.list.curselection()
        if not sel:return
        row=self.plan['rows'][sel[0]];old=row['old'];new=row['proposal']
        self.text.configure(state='normal');self.text.delete('1.0','end')
        self.text.insert('end',f"当前：{old['title']} / {old['subtitle']}\n")
        if new:self.text.insert('end',f"建议：{new['title']} / {new['subtitle']}\n{row['detail']}")
        else:self.text.insert('end',row['detail'])
        self.text.configure(state='disabled')
    def preview(self):
        if self.studio.busy:return
        ids=[n for n,v in self.choices.items() if v.get()]
        if not ids:return messagebox.showinfo('请选择','请勾选要预览的建议页',parent=self.win)
        self.changed();rev=self.rev
        self.studio.start('正在渲染选中的故事策划……',lambda:report_planner.preview(self.project,self.plan,ids),
            lambda result:self.show(result,rev))
    def show(self,result,rev):
        if not self.win.winfo_exists() or rev!=self.rev:return
        self.manifest,self.images,_=result
        pics=list(self.images.values())
        if len(pics)==1:
            im=pics[0].copy();im.thumbnail((400,600))
        else:
            cols=min(3,len(pics));rows=(len(pics)+cols-1)//cols
            w,h=106,188;im=Image.new('RGB',(cols*(w+8),rows*(h+8)),'#f6f2e9')
            for i,pic in enumerate(pics):
                p=pic.copy();p.thumbnail((w,h));im.paste(p,((i%cols)*(w+8),(i//cols)*(h+8)))
        self.pic=ImageTk.PhotoImage(im);self.preview_label.configure(image=self.pic,text='')
        self.apply_btn.configure(state='normal')
    def apply(self):
        if not self.manifest or self.studio.busy:return
        manifest=self.manifest;ids=manifest['selected']
        self.win.destroy();self.dialog.win.destroy()
        def done(result):
            pages,images=result;self.studio.quick_applied(pages,ids[0]-1,images,ids)
        self.studio.start('正在核验并应用选中的策划……',lambda:report_planner.apply(self.project,manifest),done)
