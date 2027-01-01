"""A personal-year discovery board with source photos, voice and real preview."""
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import ImageTk
import discoveries
import review
from report_planner_ui import ReportPlanner
from story_replan_ui import StoryReplanDialog
from story_style_ui import StoryStyleDialog


class DiscoveryDialog:
    def __init__(self,studio):
        self.studio=studio;self.project=studio.project
        self.win=tk.Toplevel(studio.root);self.win.title('年度发现 · 从真实照片读出自己的故事')
        self.win.transient(studio.root);self.win.grab_set()
        body=ttk.Frame(self.win,padding=12);body.pack(fill='both',expand=True)
        left=ttk.Frame(body,padding=6);left.pack(side='left',fill='y',anchor='n')
        right=ttk.Frame(body,padding=6);right.pack(side='left',anchor='n')
        self.voices={v:k for k,v in discoveries.VOICES.items()}
        self.hemis={'北半球月份':'north','南半球月份':'south'}
        self.focuses={v:k for k,v in discoveries.FOCUSES.items()}
        self.voice=tk.StringVar(value=next(iter(self.voices)));self.hemi=tk.StringVar(value=next(iter(self.hemis)));self.focus=tk.StringVar(value=next(iter(self.focuses)))
        ttk.Label(left,text='想用什么语气讲故事？').pack(anchor='w')
        v=ttk.Combobox(left,textvariable=self.voice,values=list(self.voices),state='readonly',width=29);v.pack(fill='x',pady=4)
        h=ttk.Combobox(left,textvariable=self.hemi,values=list(self.hemis),state='readonly',width=29);h.pack(fill='x',pady=4)
        ttk.Label(left,text='这一年，想重点回顾什么？').pack(anchor='w')
        f=ttk.Combobox(left,textvariable=self.focus,values=list(self.focuses),state='readonly',width=29);f.pack(fill='x',pady=4)
        self.summary=ttk.Label(left,text='',wraplength=445);self.summary.pack(anchor='w',pady=4)
        self.list=tk.Listbox(left,width=48,height=11,exportselection=False);self.list.pack(fill='x',pady=4)
        self.detail=tk.Text(left,height=7,width=48,wrap='word',bg='#fff9ee',relief='flat');self.detail.pack(fill='x')
        self.evidence=ttk.Frame(left);self.evidence.pack(fill='x',pady=5)
        ttk.Button(left,text='预览应用推荐文案',command=self.preview,style='Accent.TButton').pack(fill='x',pady=5)
        self.apply_button=ttk.Button(left,text='确认应用到建议页',command=self.apply,state='disabled');self.apply_button.pack(fill='x')
        ttk.Button(left,text='九角度整册策划',command=self.open_planner).pack(fill='x',pady=4)
        ttk.Button(left,text='按故事重新选片',command=self.open_replan).pack(fill='x',pady=4)
        ttk.Button(left,text='让故事决定风格',command=self.open_style).pack(fill='x',pady=4)
        self.picture=ttk.Label(right,text='选择一个发现，看看真实海报效果',anchor='center');self.picture.pack()
        self.revision=0;self.manifest=None
        v.bind('<<ComboboxSelected>>',self.refresh);h.bind('<<ComboboxSelected>>',self.refresh);f.bind('<<ComboboxSelected>>',self.refresh)
        self.list.bind('<<ListboxSelect>>',self.select)
        self.refresh()
    def open_style(self):
        if self.studio.busy:return
        try:StoryStyleDialog(self)
        except (ValueError,OSError,KeyError) as e:messagebox.showerror("无法策划风格",str(e),parent=self.win)
    def open_replan(self):
        if self.studio.busy:return
        try:StoryReplanDialog(self)
        except (ValueError,OSError,KeyError) as e:messagebox.showerror("无法创建重排",str(e),parent=self.win)
    def open_planner(self):
        if self.studio.busy:return
        try:ReportPlanner(self)
        except (ValueError,OSError,KeyError) as e:messagebox.showerror('策划无法生成',str(e),parent=self.win)
    def changed(self):
        self.revision+=1;self.manifest=None;self.apply_button.configure(state='disabled');self.picture.configure(image='',text='先预览拟应用页')
    def refresh(self,*_):
        self.changed()
        r=discoveries.build(self.project,self.voices[self.voice.get()],self.hemis[self.hemi.get()],self.focuses[self.focus.get()])
        self.report=r;self.cards=r['cards'];self.list.delete(0,'end')
        counts=r['counts'];self.summary.configure(text=f"{counts['selected']} 张不重复照片 · {counts['dated']} 张精确日期 · {counts.get('month_only',0)} 张仅知月份 · {counts['unknown_dates']} 张未知\n不猜测经历、关系或心情。")
        for c in self.cards:self.list.insert('end',f'{c["label"]}｜{c["title"]}')
        if self.cards:self.list.selection_set(0);self.select()
    def current(self):
        selected=self.list.curselection()
        return self.cards[selected[0]] if selected else None
    def select(self,*_):
        self.changed();c=self.current()
        if c is None:return
        self.detail.configure(state='normal');self.detail.delete('1.0','end')
        self.detail.insert('end',f'{c["title"]}\n{c["subtitle"]}\n建议第{c["target_page"]}页；{len(c["evidence_ids"])}张依据（本页{c["local_evidence"]}）。\n{c["detail"]}')
        self.detail.configure(state='disabled')
        for child in self.evidence.winfo_children():child.destroy()
        ids=c['evidence_ids'];self.pics=[]
        for j,key in enumerate(ids[:6]):
            try:
                a=self.studio.assets[key];im=review.load_photo(self.project,a);im.thumbnail((65,65))
                pic=ImageTk.PhotoImage(im);self.pics.append(pic)
                ttk.Label(self.evidence,image=pic).grid(row=0,column=j,padx=2)
                ttk.Label(self.evidence,text=key,style='Small.TLabel').grid(row=1,column=j)
            except (OSError,KeyError,ValueError):continue
    def preview(self):
        if self.studio.busy:return
        c=self.current()
        if c is None:return
        self.changed();rev=self.revision;cid=c['id'];voice=self.voices[self.voice.get()];hemi=self.hemis[self.hemi.get()];focus=self.focuses[self.focus.get()]
        self.studio.start('正在提取证据并渲染建议页……',lambda:discoveries.preview(self.project,cid,voice,hemi,focus),
                          lambda result:self.result(result,rev))
    def result(self,result,rev):
        if not self.win.winfo_exists() or self.revision!=rev:return
        m,im,_=result;self.manifest=m;self.im=im;small=im.copy();small.thumbnail((330,530))
        self.pic=ImageTk.PhotoImage(small);self.picture.configure(image=self.pic,text='')
        self.apply_button.configure(state='normal')
    def apply(self):
        if not self.manifest or self.studio.busy:return
        m=self.manifest;im=self.im;self.win.destroy()
        def done(result):
            pages,i=result;self.studio.quick_applied(pages,i,{i+1:im},[i+1])
        self.studio.start('正在核验故事依据并应用本页文案……',lambda:discoveries.apply(self.project,m),done)
