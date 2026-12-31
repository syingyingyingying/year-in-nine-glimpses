"""Thumbnail-first review of local model suggestions. All changes are explicit."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import ImageTk
from pathlib import Path
from uuid import uuid4
import nine
import review
import vision
from review_session import ReviewSession, CATEGORY_NAMES


class ModelReview:
    PAGE_SIZE = 8
    STATES = {'待审核':'pending', '全部':'all', '已确认':'accepted', '已跳过':'skipped'}
    CATEGORIES = {'全部类别':'all', **{v:k for k,v in CATEGORY_NAMES.items()}}

    def __init__(self, parent, project, payload, on_approve):
        self.project=Path(project)
        self.session=ReviewSession(project,payload)
        self.on_approve=on_approve
        self.saved_decisions=dict(self.session.decisions)
        self.page=0
        self.visible=[]
        self.checks={}
        self.photos=[]
        self.win=tk.Toplevel(parent)
        self.win.title('YING · 离线识图审核')
        self.win.geometry('1120x820')
        self.win.minsize(960,740)
        self.win.transient(parent)
        outer=ttk.Frame(self.win,padding=14)
        outer.pack(fill='both',expand=True)
        ttk.Label(outer,text='照片分类 · 看图确认',font=('Microsoft YaHei UI',20,'bold')).pack(anchor='w')
        ttk.Label(outer,text='建议仅供参考；先勾选照片再确认。暂不确定的照片仍保留在报告素材中。').pack(anchor='w',pady=(4,10))
        filters=ttk.Frame(outer);filters.pack(fill='x')
        self.state=tk.StringVar(value='待审核')
        self.category=tk.StringVar(value='全部类别')
        self.search=tk.StringVar()
        for var,values in ((self.state,list(self.STATES)),(self.category,list(self.CATEGORIES))):
            cb=ttk.Combobox(filters,state='readonly',textvariable=var,values=values,width=16)
            cb.pack(side='left',padx=(0,6))
            cb.bind('<<ComboboxSelected>>',self.filter_changed)
        ttk.Label(filters,text='搜索照片').pack(side='left',padx=5)
        entry=ttk.Entry(filters,textvariable=self.search,width=18)
        entry.pack(side='left',fill='x',expand=True)
        ttk.Button(filters,text='筛选',command=self.filter_changed).pack(side='left',padx=5)
        entry.bind('<Return>',self.filter_changed)
        self.page_text=tk.StringVar()
        ttk.Label(filters,textvariable=self.page_text).pack(side='right')
        self.grid=ttk.Frame(outer);self.grid.pack(fill='both',expand=True,pady=8)
        for col in range(4): self.grid.columnconfigure(col,weight=1,uniform='photo')
        for row in range(2): self.grid.rowconfigure(row,weight=1,uniform='photo')
        actions=ttk.Frame(outer);actions.pack(fill='x')
        ttk.Button(actions,text='上一页',command=lambda:self.move(-1)).pack(side='left')
        ttk.Button(actions,text='下一页',command=lambda:self.move(1)).pack(side='left',padx=5)
        ttk.Button(actions,text='勾选本页',command=lambda:self.select_page(True)).pack(side='left',padx=5)
        ttk.Button(actions,text='清空勾选',command=lambda:self.select_page(False)).pack(side='left')
        ttk.Button(actions,text='撤回勾选项审核',command=lambda:self.perform(lambda:self.session.reset(self.selected()))).pack(side='left',padx=5)
        ttk.Button(actions,text='确认勾选项的建议',command=self.accept).pack(side='right')
        labels=ttk.Frame(outer);labels.pack(fill='x',pady=8)
        self.labels={l:tk.BooleanVar() for l in vision.LABELS if l!='unknown'}
        for index,(l,var) in enumerate(self.labels.items()):
            ttk.Checkbutton(labels,text=CATEGORY_NAMES[l],variable=var).grid(row=index//5,column=index%5,sticky='w',padx=6)
        ttk.Button(labels,text='将勾选项改成以上分类',command=self.correct).grid(row=0,column=5,padx=5,sticky='ew')
        ttk.Button(labels,text='暂不使用勾选项的标签',command=self.skip).grid(row=1,column=5,padx=5,sticky='ew')
        footer=ttk.Frame(outer);footer.pack(fill='x')
        self.summary=tk.StringVar()
        ttk.Label(footer,textvariable=self.summary).pack(side='left')
        ttk.Button(footer,text='保存审核进度',command=self.checkpoint).pack(side='right',padx=5)
        ttk.Button(footer,text='应用已确认分类',command=self.approve,style='Accent.TButton').pack(side='right')
        self.win.protocol('WM_DELETE_WINDOW',self.close)
        self.render()

    def close(self):
        if self.session.decisions!=self.saved_decisions and not messagebox.askyesno('退出审核','本次审核有未保存的决定。退出将丢弃这些决定，照片和海报不会改变。确认退出？',parent=self.win):return
        parent=self.win.master;self.win.destroy()
        if parent.winfo_exists():parent.grab_set()

    def filter_changed(self,_=None):
        self.page=0
        self.render()

    def move(self,delta):
        self.page=max(0,self.page+delta)
        self.render()

    def selected(self):
        return [i for i,var in self.checks.items() if var.get()]

    def select_page(self,value):
        for var in self.checks.values():var.set(value)

    def render(self):
        for w in self.grid.winfo_children():w.destroy()
        self.checks={};self.photos=[]
        ids=self.session.candidates(self.STATES[self.state.get()],self.CATEGORIES[self.category.get()],self.search.get())
        pages=max(1,(len(ids)+self.PAGE_SIZE-1)//self.PAGE_SIZE)
        self.page=min(self.page,pages-1)
        self.visible=ids[self.page*self.PAGE_SIZE:(self.page+1)*self.PAGE_SIZE]
        self.page_text.set(f'{self.page+1}/{pages} 页 · {len(ids)} 张')
        for index,i in enumerate(self.visible):
            x=self.session.items[i];a=self.session.assets[i]
            card=ttk.Frame(self.grid,padding=5,relief='groove')
            card.grid(row=index//4,column=index%4,sticky='nsew',padx=4,pady=4)
            im=review.load_photo(self.project,a);im.thumbnail((240,175))
            pic=ImageTk.PhotoImage(im);self.photos.append(pic)
            photo=ttk.Button(card,image=pic,command=lambda i=i:self.enlarge(i))
            photo.pack(fill='both',expand=True)
            effective=self.session.decisions.get(i,x['labels'])
            status='待审核' if i not in self.session.decisions else '已确认' if effective else '已跳过'
            tag=' / '.join(CATEGORY_NAMES[l] for l in effective) or '无标签'
            var=tk.BooleanVar();self.checks[i]=var
            ttk.Checkbutton(card,text=f'{i} · {status}',variable=var).pack(anchor='w')
            ttk.Label(card,text=tag,wraplength=220).pack(anchor='w')
            if x['labels']==['unknown'] and x.get('scores'):
                ranked=sorted(x['scores'],key=lambda k:-x['scores'][k])[:2]
                ttk.Label(card,text='候选：'+' / '.join(CATEGORY_NAMES.get(k,k) for k in ranked),wraplength=220).pack(anchor='w')
        if not self.visible:ttk.Label(self.grid,text='没有符合条件的照片。可切换到全部或其他分类。').grid(row=0,column=0,columnspan=4)
        accepted=sum(bool(l) for l in self.session.decisions.values())
        skipped=len(self.session.decisions)-accepted
        self.summary.set(f'确认 {accepted} · 跳过 {skipped} · 待审 {len(self.session.items)-accepted-skipped}')

    def enlarge(self,i):
        win=tk.Toplevel(self.win);win.title('查看照片 '+i);win.transient(self.win)
        im=review.load_photo(self.project,self.session.assets[i]);im.thumbnail((900,650))
        win.pic=ImageTk.PhotoImage(im)
        ttk.Label(win,image=win.pic).pack(padx=10,pady=8)
        ttk.Label(win,text=Path(self.session.assets[i]['file']).name,wraplength=850).pack(padx=8,pady=6)
        def close():
            win.destroy()
            if self.win.winfo_exists():self.win.grab_set()
        ttk.Button(win,text='返回审核',command=close).pack(pady=8)
        win.grab_set()
        win.protocol('WM_DELETE_WINDOW',close)

    def perform(self,fn):
        try:fn();self.render()
        except ValueError as e:messagebox.showerror('请检查选择',str(e),parent=self.win)

    def accept(self):
        self.perform(lambda:self.session.accept_suggestions(self.selected()))

    def correct(self):
        chosen=[l for l,v in self.labels.items() if v.get()]
        if not chosen:return messagebox.showinfo('选择分类','请勾选 1–3 个类别。',parent=self.win)
        self.perform(lambda:self.session.decide(self.selected(),chosen))

    def skip(self):
        self.perform(lambda:self.session.decide(self.selected(),[]))

    def checkpoint(self):
        path=filedialog.asksaveasfilename(parent=self.win,initialdir=self.project,initialfile='审核进度-'+uuid4().hex[:8]+'.json',defaultextension='.json',filetypes=[('JSON','*.json')])
        if not path:return
        try:
            if Path(path).exists():raise ValueError('请使用新文件名，保留上次进度。')
            review._atomic(path,self.session.checkpoint())
            self.saved_decisions=dict(self.session.decisions)
        except Exception as e:return messagebox.showerror('无法保存',str(e),parent=self.win)
        messagebox.showinfo('已保存','仅保存审核进度，未改变海报。可从照片审核窗口继续打开。',parent=self.win)

    def approve(self):
        try:payload=self.session.approved_payload()
        except ValueError as e:return messagebox.showinfo('未应用',str(e),parent=self.win)
        if not messagebox.askyesno('应用确认分类',f"仅应用已确认的 {len(payload['items'])} 张照片分类；其余照片不变。此操作将重新分配九页，可能替换自定义草稿标题。原草稿可恢复，已导出的成品不覆盖。继续？",parent=self.win):return
        try:
            path=self.project/('visual-reviewed-'+uuid4().hex[:12]+'.json')
            review._atomic(path,payload)
        except Exception as e:return messagebox.showerror('无法保存',str(e),parent=self.win)
        parent=self.win.master;self.win.destroy()
        if parent.winfo_exists():parent.grab_set()
        self.on_approve(path)
