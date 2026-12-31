'''Photo reviewer: inspect, correct, preview, and replan only with confirmation.'''
import tkinter as tk
from tkinter import ttk,messagebox
import threading
import queue
from PIL import ImageTk
from pathlib import Path
import nine
import review
import photo_insights
import vision
import local_vision
import os
from uuid import uuid4
from model_review import ModelReview
from tkinter import filedialog

class PhotoReview:
    def __init__(self,parent,project,on_change):
        self.project=Path(project);self.on_change=on_change
        self.win=tk.Toplevel(parent);self.win.title('年度九格 / 照片审核与说明')
        self.win.geometry('1090x760');self.win.minsize(960,700);self.win.configure(bg='#f6f2e9')
        self.win.transient(parent)
        self.busy=False;self.events=queue.Queue();self.selected=None;self.undo_name=None;self.map={}
        outer=ttk.Frame(self.win,padding=(17,14));outer.pack(fill='both',expand=True)
        ttk.Label(outer,text='照片详情 · 审核和纠正',font=('Microsoft YaHei UI',20,'bold')).pack(anchor='w')
        ttk.Label(outer,text='确认照片说明、时间和分类。仅改说明不会重排其他页面；重新分配需单独确认。',style='Small.TLabel').pack(anchor='w',pady=(4,10))
        pane=ttk.Frame(outer);pane.pack(fill='both',expand=True);pane.columnconfigure(0,weight=2);pane.columnconfigure(1,weight=3);pane.columnconfigure(2,weight=3);pane.rowconfigure(0,weight=1)
        left=ttk.Frame(pane,padding=(0,0,12,0));left.grid(row=0,column=0,sticky='nsew')
        middle=ttk.Frame(pane,padding=(0,0,12,0));middle.grid(row=0,column=1,sticky='nsew')
        right=ttk.Frame(pane);right.grid(row=0,column=2,sticky='nsew')
        self.search=tk.StringVar();self.filter=tk.StringVar(value='全部照片')
        ttk.Entry(left,textvariable=self.search).pack(fill='x',pady=4)
        self.search.trace_add('write',lambda *_: self.populate())
        f=ttk.Combobox(left,state='readonly',textvariable=self.filter,
                       values=('全部照片','缺少日期','缺少说明','已排除','未选用'))
        f.pack(fill='x',pady=4);f.bind('<<ComboboxSelected>>',lambda _:self.populate())
        lrow=ttk.Frame(left);lrow.pack(fill='both',expand=True,pady=5)
        self.listbox=tk.Listbox(lrow,exportselection=False,bg='#fffdf6',fg='#203b38',
                               selectbackground='#23584e',selectforeground='white',bd=0,
                               font=('Microsoft YaHei UI',10))
        bar=ttk.Scrollbar(lrow,command=self.listbox.yview);self.listbox.configure(yscrollcommand=bar.set)
        self.listbox.pack(side='left',fill='both',expand=True);bar.pack(side='right',fill='y')
        self.listbox.bind('<<ListboxSelect>>',self.pick)
        self.count=tk.StringVar();ttk.Label(left,textvariable=self.count,style='Small.TLabel').pack(anchor='w')
        self.img=ttk.Label(middle,text='选择左侧照片',anchor='center',background='#e3ece4')
        self.img.pack(fill='both',expand=True,pady=(4,8));self.detail=tk.StringVar()
        ttk.Label(middle,textvariable=self.detail,wraplength=325,style='Small.TLabel').pack(fill='x')
        ttk.Button(middle,text='分析全部照片（色彩和曝光线索）',command=self.analyze).pack(fill='x',pady=5)
        ttk.Button(middle,text='生成视觉标注联系表（仅本地）',command=self.sheets).pack(fill='x',pady=5)
        ttk.Button(middle,text='导入并确认视觉分类 JSON',command=self.import_visual).pack(fill='x',pady=5)
        ttk.Button(middle,text='Local AI / 离线识图',command=self.auto_vision).pack(fill='x',pady=5)
        ttk.Button(middle,text='继续识图审核（已保存进度）',command=self.resume_vision).pack(fill='x',pady=5)
        self.vars={k:tk.StringVar() for k in ('caption','date','city','event','tags','priority','page')}
        self.people=tk.BooleanVar();self.exclude=tk.BooleanVar()
        for label,k in [('图片说明（原话）','caption'),('日期 YYYY-MM-DD','date'),('城市 / 地点','city'),('事件','event'),('标签（逗号分隔）','tags'),('重要程度 0–1000','priority')]:
            ttk.Label(right,text=label).pack(anchor='w')
            ttk.Entry(right,textvariable=self.vars[k]).pack(fill='x',pady=(2,8))
        ttk.Label(right,text='指定页面 0=自由分配').pack(anchor='w')
        ttk.Combobox(right,textvariable=self.vars['page'],values=[str(x) for x in range(10)],state='readonly').pack(fill='x',pady=(2,6))
        ttk.Checkbutton(right,text='这是包含人物的照片（用户确认）',variable=self.people).pack(anchor='w',pady=2)
        ttk.Checkbutton(right,text='不纳入年度报告（保留原件）',variable=self.exclude).pack(anchor='w',pady=2)
        ttk.Button(right,text='仅保存图片说明（保留其他8页）',style='Accent.TButton',command=self.caption_only).pack(fill='x',pady=(11,5))
        ttk.Button(right,text='确认分类并重新分配九页',command=self.reclassify).pack(fill='x',pady=5)
        ttk.Button(right,text='撤回本次最近编辑',command=self.undo).pack(fill='x',pady=5)
        self.status=tk.StringVar(value='就绪')
        ttk.Label(outer,textvariable=self.status,style='Small.TLabel',wraplength=980).pack(fill='x',pady=(10,0))
        self.reload();self.win.after(100,self.poll)
        self.win.protocol('WM_DELETE_WINDOW',self.close)
    def close(self):
        if self.busy:messagebox.showinfo('正在处理','请等待本次操作完成。',parent=self.win);return
        self.win.destroy()
    def reload(self,selected=None):
        self.assets={a['id']:a for a in nine.read(self.project/'assets.json')}
        self.pages=nine.read(self.project/'board_plan.json')
        self.map={s['id']:i+1 for i,p in enumerate(self.pages) for s in p['slots']}
        path=self.project/'photo_insights.json'
        self.visual={r['id']:r['visual'] for r in nine.read(path)} if path.exists() else {}
        self.populate(selected)
    def populate(self,selected=None):
        if not hasattr(self,'assets'):return
        k=self.search.get().casefold().strip();f=self.filter.get()
        self.ids=[];self.listbox.delete(0,'end')
        for a in self.assets.values():
            if k and k not in (a['file']+' '+a.get('caption','')+' '+str(a.get('tags',''))).casefold():continue
            if f=='缺少日期' and a.get('date'):continue
            if f=='缺少说明' and a.get('caption'):continue
            if f=='已排除' and not a.get('exclude'):continue
            if f=='未选用' and a['id'] in self.map:continue
            self.ids.append(a['id']);status='排除' if a.get('exclude') else f"第{self.map[a['id']]}页" if a['id'] in self.map else '未选'
            self.listbox.insert('end',f"{a['id']}  {status}  {Path(a['file']).name[:15]}")
        self.count.set(f'{len(self.ids)} / {len(self.assets)} 张')
        if self.ids:
            at=self.ids.index(selected) if selected in self.ids else 0
            self.listbox.selection_set(at);self.listbox.see(at);self.show(self.ids[at])
        else:self.selected=None;self.img.configure(image='',text='没有符合条件的照片');self.detail.set('')
    def pick(self,_):
        q=self.listbox.curselection()
        if q and not self.busy:self.show(self.ids[q[0]])
    def show(self,id):
        self.selected=id;a=self.assets[id]
        im=review.load_photo(self.project,a)
        v=self.visual.get(id) or a.get('visual') or photo_insights.inspect(im)
        im.thumbnail((310,440));self.pic=ImageTk.PhotoImage(im);self.img.configure(image=self.pic,text='')
        state=f"第{self.map[id]}页" if id in self.map else '未选用'
        self.detail.set(f"{a['file']}\n{a['width']}×{a['height']} · {v['orientation']} · {state}\n色彩：{v['tone']}；亮度：{v['brightness']}／255\n像素质量线索：{v['quality_hint']:.2f}（仅辅助）\n"+'；'.join(v.get('flags',[]))+'\n视觉标签：'+', '.join((a.get('visual_annotation') or {}).get('labels',[])))
        for k,x in self.vars.items():
            value=a.get(k,'')
            if k=='date':value=str(value or '')[:10].replace(':','-')
            if k=='tags' and isinstance(value,list):value=', '.join(value)
            x.set(value if value is not None else '')
        self.people.set(bool(a.get('people')));self.exclude.set(bool(a.get('exclude')))
    def start(self,label,func,done):
        if self.busy:return
        self.busy=True;self.status.set(label)
        def worker():
            try:self.events.put((True,func(),done))
            except Exception as e:self.events.put((False,str(e),done))
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        try:
            ok,value,done=self.events.get_nowait();self.busy=False
            if ok:
                try:done(value)
                except Exception as e:messagebox.showerror('无法完成',str(e),parent=self.win)
            else:self.status.set('未保存，原草稿已保留');messagebox.showerror('无法完成',value,parent=self.win)
        except queue.Empty:pass
        if self.win.winfo_exists():self.win.after(100,self.poll)
    def finish(self,result,id):
        self.undo_name=result['backup'];self.reload(id);self.on_change()
        self.status.set('已保存；重新分配9页' if result['replanned'] else '已保存说明，仅受影响页改变')
    def caption_only(self):
        if self.selected is None:return
        id=self.selected;caption=self.vars['caption'].get()
        self.start('正在验证本页排版……',lambda:review.apply(self.project,id,{'caption':caption}),lambda r:self.finish(r,id))
    def reclassify(self):
        if self.selected is None:return
        id=self.selected;a=self.assets[id]
        changes={k:v.get() for k,v in self.vars.items()}
        display_date=str(a.get('date') or '')[:10].replace(':','-')
        if changes['date']==display_date:changes.pop('date')
        changes.update(people=self.people.get(),exclude=self.exclude.get())
        if not messagebox.askyesno('确认重新分配','这会重新安排可能受影响的九页，并保存原资产清单和草稿快照；已经导出的成品不受影响。继续？',parent=self.win):return
        self.start('正在根据确认信息重新分配……',lambda:review.apply(self.project,id,changes,True),lambda r:self.finish(r,id))
    def analyze(self):
        self.start('正在本地计算色彩、尺寸、曝光和边缘线索……',lambda:review.analyze_existing(self.project),lambda r:(self.reload(self.selected),self.status.set(f'分析完成：{len(r)}张；不推断人物、地点或故事')))
    def sheets(self):
        path=filedialog.asksaveasfilename(parent=self.win,title='新建联系表目录名',initialfile='视觉标注联系表')
        if not path:return
        self.start('正在本地制作联系表，不会上传……',lambda:vision.contact_sheets(self.project,path),
                   lambda r:self.status.set(f'联系表已生成：{len(r)}张；请自行授权选择是否交给有视觉能力的模型。'))
    def import_visual(self):
        path=filedialog.askopenfilename(parent=self.win,filetypes=[('视觉标注 JSON','*.json')])
        if not path:return
        try:items=vision.validate(self.project,nine.read(Path(path)))
        except Exception as e:return messagebox.showerror('格式不匹配',str(e),parent=self.win)
        if not messagebox.askyesno('确认视觉标签',f'检测到 {len(items)} 张照片的标签。请确认这些是经过审阅的画面分类；将重新分配九页，并保留旧草稿。是否继续？',parent=self.win):return
        self.start('正在应用确认过的视觉标签……',lambda:vision.approve(self.project,path),self.visual_done)
    def auto_vision(self):
        if self.busy:return
        model=os.environ.get('YING_VISION_MODEL','')
        if not model or not Path(model).is_dir():
            model=filedialog.askdirectory(parent=self.win,title='Select local SigLIP model folder (see LOCAL.md)')
        if not model:return
        path=self.project/('visual-auto-'+uuid4().hex[:12]+'.json')
        self.start('Running local image classification; no upload...',lambda:local_vision.run(self.project,model,path),self.show_model_review)
    def resume_vision(self):
        if self.busy:return
        path=filedialog.askopenfilename(parent=self.win,initialdir=self.project,filetypes=[('JSON','*.json')])
        if not path:return
        try:self.show_model_review(nine.read(Path(path)))
        except Exception as e:messagebox.showerror('无法继续审核',str(e),parent=self.win)
    def show_model_review(self,payload):
        self.status.set('Model suggestions saved. Review before applying.')
        dialog=ModelReview(self.win,self.project,payload,lambda p:self.start('Applying approved visual categories...',lambda:vision.approve(self.project,p),self.visual_done))
        dialog.win.grab_set()
    def visual_done(self,result):
        self.undo_name=result['backup'];self.reload(self.selected);self.on_change()
        self.status.set(f"已应用 {result['annotated']} 张视觉标签；旧草稿可撤回。")
    def undo(self):
        if not self.undo_name:return messagebox.showinfo('无可撤回记录','本次打开后尚未编辑。',parent=self.win)
        if not messagebox.askyesno('撤回','恢复最近编辑前的草稿和照片信息，保留成品？',parent=self.win):return
        name=self.undo_name
        self.start('正在还原快照……',lambda:review.restore(self.project,name),self.undo_done)
    def undo_done(self,name):
        self.undo_name=name;self.reload(self.selected);self.on_change();self.status.set('已恢复快照，可再次撤回。')
