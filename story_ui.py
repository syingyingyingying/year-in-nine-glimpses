"""Local editor for source-grounded story suggestions."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import ImageTk
import nine
import story

class StoryReview:
    def __init__(self,root,project,done):
        self.project=Path(project);self.done=done;self.backup=None
        self.win=tk.Toplevel(root);self.win.title('年度故事 · 数据与文案审核');self.win.geometry('960x700');self.win.minsize(870,620)
        self.brief=story.build_brief(self.project);self.voice=tk.StringVar(value='playful')
        self.payload=story.draft(self.project);self.current=None
        header=ttk.Frame(self.win,padding=14);header.pack(fill='x')
        ttk.Label(header,text='给相册写一个有依据的故事',font=('Microsoft YaHei UI',19,'bold')).pack(anchor='w')
        t=self.brief['totals']
        ttk.Label(header,text=f"已选 {t['selected']} 张 | 精确日期 {t['dated']} 张 | 仅月份 {t.get('month_only',0)} 张 | 日期未知 {t['unknown_dates']} 张 | 明确地点标签 {len(self.brief['cities'])} 个").pack(anchor='w',pady=(5,0))
        top=ttk.Frame(self.win,padding=(14,0));top.pack(fill='x')
        ttk.Label(top,text='文案方向').pack(side='left')
        ttk.Combobox(top,textvariable=self.voice,values=['playful','plain','warm'],state='readonly',width=12).pack(side='left',padx=4)
        ttk.Button(top,text='重新起草',command=self.regenerate).pack(side='left',padx=3)
        ttk.Button(top,text='导出本地故事资料 JSON',command=self.export_brief).pack(side='left',padx=3)
        ttk.Button(top,text='导入故事文案 JSON',command=self.import_draft).pack(side='left',padx=3)
        body=ttk.Frame(self.win,padding=14);body.pack(fill='both',expand=True);body.columnconfigure(1,weight=1);body.rowconfigure(0,weight=1)
        self.list=tk.Listbox(body,width=25,exportselection=False,font=('Microsoft YaHei UI',11));self.list.grid(row=0,column=0,sticky='nsew',padx=(0,12));self.list.bind('<<ListboxSelect>>',self.select)
        right=ttk.Frame(body);right.grid(row=0,column=1,sticky='nsew')
        self.title=tk.StringVar();self.subtitle=tk.StringVar();self.hint=tk.StringVar()
        for label,var in [('标题',self.title),('副标题',self.subtitle)]:
            ttk.Label(right,text=label).pack(anchor='w');ttk.Entry(right,textvariable=var).pack(fill='x',pady=(3,8))
        ttk.Label(right,textvariable=self.hint,wraplength=610,justify='left').pack(anchor='w',pady=4)
        self.preview=ttk.Label(right,text='点击预览，检查实际排版',anchor='center');self.preview.pack(fill='both',expand=True)
        bottom=ttk.Frame(self.win,padding=12);bottom.pack(fill='x')
        ttk.Button(bottom,text='预览本页',command=self.show_preview).pack(side='left')
        ttk.Button(bottom,text='恢复上次故事修改',command=self.undo).pack(side='left',padx=5)
        ttk.Button(bottom,text='仅批准本页',command=lambda:self.apply(False)).pack(side='right',padx=4)
        ttk.Button(bottom,text='批准全部当前草稿',command=lambda:self.apply(True)).pack(side='right')
        self.fill()
    def fill(self):
        self.list.delete(0,'end')
        for x in self.payload['pages']:self.list.insert('end',f"{x['page']:02}  {x['title'][:12]}")
        self.current=None
        if self.payload['pages']:
            self.list.selection_set(0);self.select(None)
    def capture(self):
        if self.current is not None:
            self.payload['pages'][self.current].update(title=self.title.get(),subtitle=self.subtitle.get())
    def select(self,_):
        sel=self.list.curselection()
        if not sel:return
        self.capture();self.current=sel[0];x=self.payload['pages'][self.current];p=self.brief['pages'][x['page']-1]
        self.title.set(x['title']);self.subtitle.set(x['subtitle'])
        evidence=' / '.join(f"{c['id']}: {c['text']}" for c in p['captions'][:5]) or '本页没有用户说明。'
        self.hint.set(f"本页 {len(p['photo_ids'])} 张 · 未知日期 {len(p['unknown_dates'])} 张\n已有说明：{evidence}\n每段文字均需确认；缺失事实不要自行推断。")
        self.preview.configure(image='',text='点击预览，检查实际排版')
    def regenerate(self):
        if not messagebox.askyesno('重新起草','会替换本窗口未批准的草稿，不改项目或成品。继续？',parent=self.win):return
        self.brief=story.build_brief(self.project);self.payload=story.draft(self.project,self.voice.get());self.fill()
    def export_brief(self):
        if not messagebox.askyesno('本地资料','资料包含私人图片编号、说明和地点，只保存本地。未经许可不要发送给外部工具。',parent=self.win):return
        p=filedialog.asksaveasfilename(parent=self.win,initialdir=self.project,initialfile='story_brief.json',defaultextension='.json')
        if not p:return
        try:
            with Path(p).open('x',encoding='utf8') as f:
                import json
                json.dump(self.brief,f,ensure_ascii=False,indent=2)
        except Exception as e:messagebox.showerror('保存失败',str(e),parent=self.win)
    def import_draft(self):
        p=filedialog.askopenfilename(parent=self.win,filetypes=[('JSON','*.json')])
        if not p:return
        try:
            payload=nine.read(Path(p));story.validate(self.project,payload);self.payload=payload;self.fill()
        except Exception as e:messagebox.showerror('草稿不可用',str(e),parent=self.win)
    def show_preview(self):
        if self.current is None:return
        try:
            self.capture();a,p,_=story.validate(self.project,self.payload);x=self.payload['pages'][self.current];n=x['page']
            page=p[n-1].copy();page.update(title=x['title'].strip(),subtitle=x['subtitle'].strip())
            im,_=nine.poster(self.project,page,n,{a['id']:a for a in a});im.thumbnail((220,390));self.pic=ImageTk.PhotoImage(im)
            self.preview.configure(image=self.pic,text='')
        except Exception as e:messagebox.showerror('请调整文案',str(e),parent=self.win)
    def apply(self,all_pages):
        if self.current is None:return
        self.capture();n=self.payload['pages'][self.current]['page']
        if not messagebox.askyesno('确认文案','确认选中范围的全部标题、副标题与事实，应用后不改变照片或版式。',parent=self.win):return
        try:
            r=story.approve(self.project,self.payload,None if all_pages else [n]);self.backup=r['backup'] or self.backup
            # Keep unapproved proposals, rebase on the plan after this title-only edit.
            self.brief=story.build_brief(self.project);self.payload['basis']=self.brief['basis']
            self.done();messagebox.showinfo('已保存',f"修改页：{r['changed_pages']}；原照片和其他版面不变。",parent=self.win)
        except Exception as e:messagebox.showerror('保存失败',str(e),parent=self.win)
    def undo(self):
        if not self.backup:return messagebox.showinfo('没有本窗口的快照','本窗口未提交修改。',parent=self.win)
        try:
            story.restore(self.project,self.backup);self.backup=None;self.brief=story.build_brief(self.project);self.payload=story.draft(self.project,self.voice.get());self.fill();self.done()
        except Exception as e:messagebox.showerror('无法恢复',str(e),parent=self.win)
