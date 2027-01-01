"""Review story-specific visual language with genuine before/after previews."""
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import ImageTk
import story_style
import style_packs


class StoryStyleDialog:
    def __init__(self,dialog):
        self.dialog=dialog;self.studio=dialog.studio;self.project=dialog.project
        self.plan=story_style.recommend(self.project,dialog.voices[dialog.voice.get()],
                                       dialog.hemis[dialog.hemi.get()],dialog.focuses[dialog.focus.get()])
        self.win=tk.Toplevel(dialog.win);self.win.title('故事决定设计 · 不只是换模板')
        self.win.transient(dialog.win);self.win.grab_set();self.win.protocol('WM_DELETE_WINDOW',self.close)
        self.rev=0;self.result=None
        body=ttk.Frame(self.win,padding=12);body.pack(fill='both',expand=True)
        left=ttk.Frame(body);left.pack(side='left',anchor='n',padx=(0,12))
        right=ttk.Frame(body);right.pack(side='left',anchor='n')
        ttk.Label(left,text='以真实的故事和已确认角度选择视觉语言。已有不同手动风格不覆盖。',wraplength=345).pack(anchor='w')
        self.checks={};self.enabled=[]
        for r in self.plan['rows']:
            n=r['page'];v=tk.BooleanVar(value=False);self.checks[n]=v
            if r['pack']:self.enabled.append(n)
            label=f"{n:02d}｜{style_packs.PACKS[r['pack']]['label']} · {r['source']}" if r['pack'] else f"{n:02d}｜{r['reason']}"
            ttk.Checkbutton(left,text=label,variable=v,state='normal' if r['pack'] else 'disabled',
                            command=self.changed).pack(anchor='w',pady=1)
        buttons=ttk.Frame(left);buttons.pack(fill='x')
        ttk.Button(buttons,text='全选可建议页',command=lambda:self.select_all(True)).pack(side='left')
        ttk.Button(buttons,text='取消全选',command=lambda:self.select_all(False)).pack(side='left')
        self.group=tk.BooleanVar(value=True);self.copy=tk.BooleanVar(value=False)
        ttk.Checkbutton(left,text='有可靠依据才重排为故事分组',variable=self.group,command=self.changed).pack(anchor='w',pady=3)
        ttk.Checkbutton(left,text='同时采用尚未确认的建议标题（可选）',variable=self.copy,command=self.changed).pack(anchor='w')
        ttk.Button(left,text='生成真实新旧效果',command=self.preview,style='Accent.TButton').pack(fill='x',pady=6)
        self.summary=ttk.Label(left,text='先选择建议页。默认不改原文。',wraplength=345);self.summary.pack(anchor='w')
        self.list=tk.Listbox(left,height=5,width=37,exportselection=False);self.list.pack(fill='x',pady=4)
        self.list.bind('<<ListboxSelect>>',self.show_page)
        self.detail=ttk.Label(left,text='',wraplength=345);self.detail.pack(anchor='w')
        self.apply_btn=ttk.Button(left,text='应用已预览的风格',state='disabled',command=self.apply);self.apply_btn.pack(fill='x',pady=4)
        ttk.Label(right,text='当前').grid(row=0,column=0);ttk.Label(right,text='建议').grid(row=0,column=1)
        self.before=ttk.Label(right,text='当前照片');self.before.grid(row=1,column=0,padx=5)
        self.after=ttk.Label(right,text='建议照片');self.after.grid(row=1,column=1,padx=5)
    def close(self):
        self.win.destroy()
        if self.dialog.win.winfo_exists():self.dialog.win.grab_set()
    def changed(self):
        self.rev+=1;self.result=None;self.apply_btn.configure(state='disabled')
        self.list.delete(0,'end');self.detail.configure(text='');self.summary.configure(text='选择已变化，请重新预览。')
        self.before.configure(image='',text='当前');self.after.configure(image='',text='建议')
    def select_all(self,on):
        for n in self.enabled:self.checks[n].set(on)
        self.changed()
    def preview(self):
        if self.studio.busy:return
        ids=[n for n in self.enabled if self.checks[n].get()]
        if not ids:return messagebox.showinfo('请选择','请先勾选建议页。',parent=self.win)
        group=self.group.get();copy=self.copy.get();self.changed();rev=self.rev
        self.studio.start('正在核验并生成故事视觉对比……',
            lambda:story_style.preview(self.project,self.plan,ids,group=group,adopt_copy=copy),
            lambda result:self.show(result,rev))
    def show(self,result,rev):
        if not self.win.winfo_exists() or self.rev!=rev:return
        self.result=result;m=result[0]
        self.summary.configure(text=f"{len(m['affected'])} 页有可用风格，{len(m['skipped'])} 页保留。"+' '.join(f"第{k}页：{v}" for k,v in m['skipped'].items()))
        for n in m['affected']:self.list.insert('end',f"{n:02d}｜{m['details'][str(n)]['label']}")
        self.list.selection_set(0);self.show_page();self.apply_btn.configure(state='normal')
    def show_page(self,*_):
        sel=self.list.curselection()
        if not self.result or not sel:return
        m,old,new,_=self.result;n=m['affected'][sel[0]];r=m['details'][str(n)]
        groups='、'.join(f"{x['title']} {x['count']}张" for x in r['groups'])
        self.detail.configure(text=f"{r['old_title']} → {r['title']}\n{(groups or '保留原分组')+(' · 密集页窄边框' if r.get('compact_frame') else '')}\n照片占比 {r['previous_coverage']:.0%} → {r['coverage']:.0%}"+(f"\n分组保留：{r['fallback']}" if r['fallback'] else ''))
        self.pics=[]
        for label,im in ((self.before,old[n]),(self.after,new[n])):
            p=im.copy();p.thumbnail((265,480));photo=ImageTk.PhotoImage(p);self.pics.append(photo);label.configure(image=photo,text='')
    def apply(self):
        if not self.result or self.studio.busy:return
        m=self.result[0];ids=m['affected'];self.win.destroy();self.dialog.win.destroy()
        def done(result):
            pages,images=result;self.studio.quick_applied(pages,ids[0]-1,images,ids)
        self.studio.start('正在验证并保存可撤回的风格……',lambda:story_style.apply(self.project,m),done)
