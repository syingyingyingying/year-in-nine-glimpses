"""Review actual readability signals, then preview one safe repair."""
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import ImageTk
import layout_choices
import visual_qa
import story


class VisualQADialog:
    def __init__(self,studio,result):
        self.studio=studio;self.project=studio.project;self.report,self.images=result
        self.win=tk.Toplevel(studio.root);self.win.title('九图排版体检 · 真实渲染')
        self.win.transient(studio.root);self.win.grab_set()
        self.revision=0;self.fix=None;self.pics=[]
        body=ttk.Frame(self.win,padding=12);body.pack(fill='both',expand=True)
        left=ttk.Frame(body);left.pack(side='left',anchor='n',padx=(0,12))
        right=ttk.Frame(body);right.pack(side='left',anchor='n')
        ttk.Label(left,text=f"{self.report['rendered_pages']}/9 页真实渲染；{self.report['issue_pages']} 页有检查提示",wraplength=350).pack(anchor='w')
        ttk.Label(left,text='提示不是审美评分；有意留白可以保留。',style='Small.TLabel',wraplength=350).pack(anchor='w',pady=4)
        if self.report['blockers']:
            ttk.Label(left,text='故事依据需修正：'+'；'.join(self.report['blockers']),wraplength=350,foreground='#a64935').pack(anchor='w')
        self.list=tk.Listbox(left,height=9,width=38,exportselection=False);self.list.pack(fill='x',pady=5)
        for r in self.report['pages']:
            count=len(r['findings']);self.list.insert('end',f"{r['page']:02d}  {r['title'][:15]}  · "+(f'{count} 项提示' if count else '未触发提醒'))
        self.list.bind('<<ListboxSelect>>',self.select)
        self.detail=tk.Text(left,height=9,width=41,wrap='word',bg='#fffdf6');self.detail.pack(fill='both',expand=True)
        self.preview_btn=ttk.Button(left,text='预览安全版式优化',command=self.preview,style='Accent.TButton');self.preview_btn.pack(fill='x',pady=5)
        self.apply_btn=ttk.Button(left,text='确认应用并可撤回',command=self.apply,state='disabled');self.apply_btn.pack(fill='x')
        row=ttk.Frame(left);row.pack(fill='x',pady=4)
        ttk.Button(row,text='调整文字设计',command=lambda:self.launch(studio.open_type)).pack(side='left',expand=True,fill='x')
        ttk.Button(row,text='编辑照片',command=lambda:self.launch(studio.open_quick)).pack(side='left',expand=True,fill='x')
        ttk.Button(left,text='返回本页编辑',command=lambda:self.launch(None)).pack(fill='x')
        self.old=ttk.Label(right,text='当前页');self.old.grid(row=1,column=0,padx=4)
        self.new=ttk.Label(right,text='安全建议');self.new.grid(row=1,column=1,padx=4)
        ttk.Label(right,text='当前真实预览').grid(row=0,column=0)
        ttk.Label(right,text='修复预览').grid(row=0,column=1)
        self.list.selection_set(0);self.select()
    def current(self):
        sel=self.list.curselection()
        return self.report['pages'][sel[0]] if sel else None
    def text(self,value):
        self.detail.configure(state='normal');self.detail.delete('1.0','end');self.detail.insert('end',value);self.detail.configure(state='disabled')
    def describe(self,m):
        if not m:return ''
        hero='是' if m['hero_is_largest'] else '否'
        return f"照片占比 {m['coverage']:.0%}｜短边最小 {m['min_photo_side']}px｜主图最大 {hero}\n小字号 {m['small_text_count']} 处｜对比提醒 {m['low_contrast_count']} 处"
    def select(self,*_):
        r=self.current()
        if not r:return
        self.revision+=1;self.fix=None;self.apply_btn.configure(state='disabled');self.pics=[]
        self.new.configure(image='',text='尚未生成建议')
        im=self.images.get(r['page'])
        if im:
            p=im.copy();p.thumbnail((250,445));pic=ImageTk.PhotoImage(p);self.pics.append(pic);self.old.configure(image=pic,text='')
        else:self.old.configure(image='',text='本页无法渲染')
        self.text(self.describe(r['metrics'])+'\n'+'\n'.join(f"{f['label']}\n{f['action']}" for f in r['findings'])+'\n'+self.report['criteria'])
        self.preview_btn.configure(state='normal' if r['findings'] and r['rendered'] and not self.report['blockers'] else 'disabled')
    def preview(self):
        if self.studio.busy:return
        r=self.current()
        if not r:return
        if story.state(self.project)[2]!=self.report['basis']:return messagebox.showinfo('草稿变化','请重新打开体检。',parent=self.win)
        self.select();rev=self.revision
        self.studio.start('正在比较真实版式指标……',lambda:visual_qa.preview_fix(self.project,r['page']),lambda result:self.show(result,rev))
    def show(self,result,rev):
        if not self.win.winfo_exists() or self.revision!=rev:return
        m,old,new,p=result;self.fix=m
        if new is None:
            self.text(self.describe(m['before'])+'\n'+m['reason'])
            self.new.configure(image='',text='保留当前版式');return
        self.pics=[]
        for label,image in ((self.old,old),(self.new,new)):
            p=image.copy();p.thumbnail((250,445));pic=ImageTk.PhotoImage(p);self.pics.append(pic);label.configure(image=pic,text='')
        self.text(f"建议：{layout_choices.LABELS[m['mode']]}\n修改前：{self.describe(m['before'])}\n修改后：{self.describe(m['after'])}\n未改动照片、说明、主图选择或其他八页。")
        self.apply_btn.configure(state='normal')
    def apply(self):
        if not self.fix or self.fix['mode'] is None or self.studio.busy:return
        m=self.fix;n=m['page'];self.win.destroy()
        def done(result):
            pages,im=result;self.studio.quick_applied(pages,n-1,{n:im},[n])
        self.studio.start('正在重新渲染核验并保存可撤回的优化……',lambda:visual_qa.apply(self.project,m),done)
    def launch(self,fn):
        r=self.current()
        if not r or self.studio.busy:return
        self.win.destroy();self.studio.refresh(r['page']-1)
        if fn:fn()
