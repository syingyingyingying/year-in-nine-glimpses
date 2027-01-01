'''Local desktop front end for YING | Year in Nine Glimpses. No network requests.'''
import os
import queue
import sys
import threading
from pathlib import Path
import shutil
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
from PIL import Image, ImageTk
import nine
import editorial
import album
import layout_choices
import photo_edit
import aspect_export
from quick_edit_ui import QuickEdit
from style_ui import StyleDialog
from crop_ui import CropDialog
from type_ui import TypeDialog
import pack_editor
import workbench
from workbench_ui import WorkbenchDialog
import visual_qa
from visual_qa_ui import VisualQADialog
import recap
from recap_ui import RecapDialog
import pack_ui
from sticker_ui import StickerDialog
from share_ui import ShareDialog
from discovery_ui import DiscoveryDialog
from narrative_ui import NarrativeDialog
from batch_notes_ui import BatchNotesDialog
from review_ui import PhotoReview
from story_ui import StoryReview

def prepare_project(project,source,notes=None):
    project,source=Path(project),Path(source)
    if project.exists():
        raise ValueError('项目目录必须尚不存在，避免覆盖原有成果。')
    if not source.exists():
        raise ValueError('照片来源不存在。')
    nine.ingest(project,source,Path(notes) if notes else None)
    nine.plan(project)
    return nine.read(project/'board_plan.json')

def edit_page(project,index,title,subtitle,lead=None):
    project=Path(project)
    target=project/'board_plan.json'
    pages=nine.read(target)
    if not 0<=index<9: raise ValueError('page')
    p=pages[index]
    title=title.strip()
    if not title: raise ValueError('请填写标题。')
    if len(title)>45 or len(subtitle)>65: raise ValueError('文案较长，请缩短标题或副标题。')
    if p['title']!=title or p['subtitle']!=subtitle.strip():p.pop('insight',None)
    p.update(title=title,subtitle=subtitle.strip())
    if lead is not None and lead!=next(s['id'] for s in p['slots'] if s['lead']):
        if lead not in {s['id'] for s in p['slots']}: raise ValueError('主图不在本页。')
        assets={s['id']:s for s in nine.read(project/'assets.json')}
        for s in p['slots']:
            s['lead']=s['id']==lead
            if p.get('edition')==3: s['weight']=3.5 if s['lead'] else 1.55 if assets[s['id']].get('people') else 1
        if p.get('edition')==3: album.rebalance(p,assets)
        else: editorial.compose(p,assets)
    sha=nine.digest(target.read_bytes())
    saved=project/('draft-'+sha[:16]+'.json')
    if not saved.exists(): shutil.copyfile(target,saved)
    nine.save(target,pages)
    return pages

def latest_export(project):
    items=sorted(Path(project).glob('v[0-9][0-9][0-9][0-9]'))
    return items[-1] if items else None

class Studio:
    def __init__(self,root):
        self.root=root;self.project=None;self.pages=[];self.i=0;self.busy=False;self.events=queue.Queue()
        root.title('YING | Year in Nine Glimpses · 年度九格');root.geometry('1170x790');root.minsize(1000,700)
        root.configure(bg='#f6f2e9')
        style=ttk.Style(root);style.theme_use('clam')
        style.configure('TFrame',background='#f6f2e9')
        style.configure('TLabel',background='#f6f2e9',foreground='#203b38',font=('Microsoft YaHei UI',10))
        style.configure('Title.TLabel',font=('Microsoft YaHei UI',29,'bold'))
        style.configure('Small.TLabel',foreground='#586d66',font=('Microsoft YaHei UI',9))
        style.configure('TButton',font=('Microsoft YaHei UI',10),padding=(12,8))
        style.configure('Accent.TButton',background='#23584e',foreground='white')
        style.map('Accent.TButton',background=[('active','#39776a')])
        header=ttk.Frame(root,padding=(24,18,24,12));header.pack(fill='x')
        ttk.Label(header,text='YING | Year in Nine Glimpses  /  年度九格',style='Title.TLabel').pack(anchor='w')
        ttk.Label(header,text='本地相册 → 9页可编辑草稿 → 多比例成品；不会上传或发布照片。',style='Small.TLabel').pack(anchor='w',pady=(4,0))
        body=ttk.Frame(root,padding=(24,0,24,12));body.pack(fill='both',expand=True)
        body.columnconfigure(0,weight=1);body.columnconfigure(1,weight=2)
        left=ttk.Frame(body,padding=(0,0,18,0));left.grid(row=0,column=0,sticky='nsew')
        right=ttk.Frame(body,padding=(15,0,0,0));right.grid(row=0,column=1,sticky='nsew')
        body.rowconfigure(0,weight=1)
        self.source=tk.StringVar();self.notes=tk.StringVar();self.dest=tk.StringVar()
        ttk.Label(left,text='01   导入素材',font=('Microsoft YaHei UI',15,'bold')).pack(anchor='w',pady=(2,8))
        self.pathfield(left,'照片文件夹或ZIP',self.source,self.pick_source,self.pick_zip)
        self.pathfield(left,'日期 / 说明 JSON 或 CSV（可选）',self.notes,self.pick_notes)
        self.pathfield(left,'新项目目录（不能已存在）',self.dest,self.pick_dest)
        ttk.Button(left,text='讲故事 · 自由成册',style='Accent.TButton',command=self.start_recap).pack(fill='x',pady=(9,3))
        ttk.Button(left,text='生成传统年度九图草稿',command=self.start_prepare).pack(fill='x',pady=(0,5))
        ttk.Button(left,text='打开已有项目',command=self.open_project).pack(fill='x',pady=(0,5))
        ttk.Button(left,text='制作向导 · 查看下一步',command=self.open_workbench,style='Accent.TButton').pack(fill='x',pady=(0,10))
        notebar=ttk.Frame(left);notebar.pack(fill='x',pady=(0,10))
        ttk.Button(notebar,text='照片审核',command=self.open_reviewer).pack(side='left',fill='x',expand=True)
        ttk.Button(notebar,text='批量补备注',command=self.open_batch_notes).pack(side='right',fill='x',expand=True,padx=(5,0))
        storybar=ttk.Frame(left);storybar.pack(fill='x',pady=(0,5))
        ttk.Button(storybar,text='年度发现',command=self.open_discoveries).pack(side='left',fill='x',expand=True)
        ttk.Button(storybar,text='本页叙事分组',command=self.open_narrative).pack(side='right',fill='x',expand=True,padx=(5,0))
        ttk.Button(left,text='Annual story / 文案审核',command=self.open_story).pack(fill='x',pady=(0,10))
        ttk.Label(left,text='02   选页与文案',font=('Microsoft YaHei UI',15,'bold')).pack(anchor='w')
        self.listbox=tk.Listbox(left,height=9,selectmode='browse',exportselection=False,bd=0,
                               bg='#fffdf6',fg='#203b38',font=('Microsoft YaHei UI',11),
                               selectbackground='#23584e',selectforeground='white')
        self.listbox.pack(fill='both',expand=True,pady=(8,8));self.listbox.bind('<<ListboxSelect>>',self.page_selected)
        ttk.Label(right,text='03   确认内容与主图',font=('Microsoft YaHei UI',15,'bold')).pack(anchor='w',pady=(2,8))
        self.title=tk.StringVar();self.subtitle=tk.StringVar();self.lead=tk.StringVar();self.info=tk.StringVar(value='请先导入或打开项目。')
        for label,var in [('本页标题',self.title),('本页副标题',self.subtitle)]:
            ttk.Label(right,text=label).pack(anchor='w');ttk.Entry(right,textvariable=var).pack(fill='x',pady=(3,8))
        ttk.Label(right,text='本页主图（按编号与文件名选择）').pack(anchor='w')
        self.leads=ttk.Combobox(right,textvariable=self.lead,state='readonly');self.leads.pack(fill='x',pady=(3,8))
        self.preview=ttk.Label(right,text='保存本页后显示草稿预览',anchor='center',background='#e3ece4')
        self.preview.pack(fill='both',expand=True,pady=(5,8))
        ttk.Label(right,textvariable=self.info,style='Small.TLabel',wraplength=550).pack(anchor='w')
        buttons=ttk.Frame(right);buttons.pack(fill='x',pady=6)
        ttk.Button(buttons,text='保存并预览本页',command=self.start_preview).pack(side='left')
        ttk.Button(buttons,text='对比本页版式',command=self.start_comparison).pack(side='left',padx=5)
        ttk.Button(buttons,text='确认并导出全部九图',style='Accent.TButton',command=self.start_export).pack(side='right')
        refine=ttk.Frame(right);refine.pack(fill='x')
        ttk.Button(refine,text='换图 / 加图 / 移出 / 换页',command=self.open_quick).pack(side='left')
        ttk.Button(refine,text='撤回最近精修',command=self.undo_quick).pack(side='left',padx=5)
        ttk.Button(refine,text='相框 / 字体',command=self.open_style).pack(side='left',padx=5)
        ttk.Button(refine,text='其他比例',command=self.open_aspect).pack(side='left',padx=5)
        ttk.Button(refine,text='打开最新成品目录',command=self.open_output).pack(side='right')
        refine2=ttk.Frame(right);refine2.pack(fill='x',pady=(4,0))
        ttk.Button(refine2,text='照片裁剪 / 恢复整图',command=self.open_crop).pack(side='left')
        ttk.Button(refine2,text='文字设计',command=self.open_type).pack(side='left',padx=6)
        ttk.Button(refine2,text='组合风格',command=self.open_pack).pack(side='left')
        ttk.Button(refine2,text='情境贴纸',command=self.open_stickers).pack(side='left',padx=6)
        ttk.Button(refine2,text='分享九图',command=self.open_share).pack(side='right')
        self.status=tk.StringVar(value='就绪 · 用户确认后才生成成品')
        ttk.Label(root,textvariable=self.status,style='Small.TLabel',padding=(24,9)).pack(fill='x',side='bottom')
        self.root.after(100,self.poll)
    def pathfield(self,parent,label,var,*commands):
        ttk.Label(parent,text=label).pack(anchor='w')
        row=ttk.Frame(parent);row.pack(fill='x',pady=(4,8))
        ttk.Entry(row,textvariable=var).pack(side='left',fill='x',expand=True)
        ttk.Button(row,text='选择',command=commands[0]).pack(side='left',padx=(5,0))
        if len(commands)>1: ttk.Button(row,text='ZIP',command=commands[1]).pack(side='left',padx=(5,0))
    def pick_source(self):
        s=filedialog.askdirectory();self.source.set(s or self.source.get())
    def pick_zip(self):
        s=filedialog.askopenfilename(filetypes=[('ZIP','*.zip')]);self.source.set(s or self.source.get())
    def pick_notes(self):
        s=filedialog.askopenfilename(filetypes=[('说明文件','*.json *.csv')]);self.notes.set(s or self.notes.get())
    def pick_dest(self):
        s=filedialog.asksaveasfilename(title='选择新项目的目录名称',initialfile='我的年度九格')
        self.dest.set(s or self.dest.get())
    def start(self,label,func,done):
        if self.busy: return messagebox.showinfo('正在处理','请等待当前操作完成。')
        self.busy=True;self.status.set(label)
        def worker():
            try:self.events.put((True,func(),done))
            except Exception as e:self.events.put((False,str(e),done))
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        try:
            ok,value,done=self.events.get_nowait();self.busy=False
            if ok:
                try:done(value);self.status.set('已完成')
                except Exception as e:messagebox.showerror('无法完成',str(e));self.status.set('请核对输入')
            else:
                self.status.set('请核对输入');messagebox.showerror('无法完成',value)
        except queue.Empty:pass
        self.root.after(100,self.poll)
    def start_recap(self):
        if self.busy:return
        if not self.source.get().strip() or not self.dest.get().strip():
            if self.project:return self.open_recap()
            return messagebox.showinfo('开始自由成册','先选择照片文件夹或 ZIP，以及新项目目录。')
        p,s,n=self.dest.get(),self.source.get(),self.notes.get()
        if Path(p).is_dir() and self.project==Path(p):return self.open_recap()
        self.start('正在导入素材，准备回忆访谈……',lambda:recap.prepare(p,s,n),lambda root:RecapDialog(self,root))
    def open_recap(self):
        if self.busy or not self.project:return
        current=self.pages[self.i]
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle'] or
            self.lead.get().split('  ',1)[0]!=next(s['id'] for s in current['slots'] if s['lead'])):
            return messagebox.showinfo('有未保存修改','请先保存当前文案与主图。')
        RecapDialog(self,self.project)
    def start_prepare(self):
        if not self.source.get().strip() or not self.dest.get().strip():
            return messagebox.showerror('缺少位置','请选择照片和新项目目录。')
        p,s,n=self.dest.get(),self.source.get(),self.notes.get()
        def done(pages):
            self.load(p,pages);self.root.after(100,self.open_workbench)
        self.start('正在导入、去重和生成草稿……',lambda:prepare_project(p,s,n),done)
    def open_project(self):
        if self.busy:return
        p=filedialog.askdirectory()
        if not p:return
        try:
            if (Path(p)/'board_plan.json').is_file():self.load(p,nine.read(Path(p)/'board_plan.json'))
            elif (Path(p)/'assets.json').is_file():RecapDialog(self,Path(p))
            else:raise ValueError('不是 YING 项目目录')
        except Exception as e: messagebox.showerror('无法打开',str(e))
    def load(self,p,pages):
        self.project=Path(p);self.pages=pages;self.last_output=None;self.assets={a['id']:a for a in nine.read(self.project/'assets.json')}
        self.refresh(0)
    def refresh(self,index):
        self.listbox.delete(0,'end')
        for i,p in enumerate(self.pages,1):self.listbox.insert('end',f"{i:02}  {p['title'][:13]}  · {len(p['slots'])}张")
        self.listbox.selection_set(index);self.listbox.activate(index);self.show(index)
    def page_selected(self,_):
        q=self.listbox.curselection()
        if q and not self.busy:self.show(q[0])
    def show(self,index):
        self.i=index;p=self.pages[index]
        self.title.set(p['title']);self.subtitle.set(p['subtitle'])
        items=[f"{s['id']}  {self.assets[s['id']]['file']}" for s in p['slots']]
        self.leads['values']=items
        self.lead.set(next(s for s in items if s.startswith(next(x['id'] for x in p['slots'] if x['lead'])+'  ')))
        self.preview.configure(image='',text='保存本页后显示草稿预览')
        self.info.set(f"本页 {len(items)} 张照片；请确认标题、人物、时间与隐私。")
    def start_preview(self):
        if not self.project:return
        p,i,t,s,lead=self.project,self.i,self.title.get(),self.subtitle.get(),self.lead.get().split('  ',1)[0]
        def worker():
            pages=edit_page(p,i,t,s,lead);a={x['id']:x for x in nine.read(p/'assets.json')}
            image,report=nine.poster(p,pages[i],i+1,a);image.thumbnail((320,540));return pages,image,report
        def done(result):
            self.pages,im,report=result;self.refresh(i)
            self.pic=ImageTk.PhotoImage(im);self.preview.configure(image=self.pic,text='')
            self.info.set(f"本页 {len(report['photos'])} 张；主图最大：{'是' if report['lead_is_largest'] else '否'}。")
        self.start('正在保存文案并渲染单页预览……',worker,done)
    def start_comparison(self):
        if not self.project or self.busy:return
        current=self.pages[self.i]
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle']
            or self.lead.get().split('  ',1)[0]!=next(s['id'] for s in current['slots'] if s['lead'])):
            return messagebox.showinfo('有未保存修改','先保存本页文案与主图，再对比版式。')
        p,i=self.project,self.i
        self.start('正在生成真实版式预览……',
                   lambda:layout_choices.compare(p,i),
                   lambda result:self.show_comparison(p,i,result))
    def show_comparison(self,p,i,result):
        manifest,images=result
        if self.project!=p or self.i!=i or layout_choices.snapshot(p)[0]!=manifest['basis']:
            return messagebox.showinfo('草稿已变化','请重新对比当前页。')
        win=tk.Toplevel(self.root);win.title('对比本页版式 · 选择后才保存')
        win.transient(self.root);win.grab_set()
        body=ttk.Frame(win,padding=14);body.pack(fill='both',expand=True)
        ttk.Label(body,text='照片、文案与主图完全相同，选择更喜欢的构图。').pack(anchor='w',pady=(0,8))
        row=ttk.Frame(body);row.pack()
        win.images=[]
        def choose(mode):
            win.destroy()
            def done(pages):
                self.pages=pages;self.refresh(i)
                im=images[mode].copy();im.thumbnail((320,540))
                self.pic=ImageTk.PhotoImage(im);self.preview.configure(image=self.pic,text='')
                self.info.set('已应用本页版式；其它八页及历史成品不变。')
            self.start('正在验证并保存所选版式……',
                       lambda:layout_choices.apply(p,manifest,mode),done)
        width=min(190,max(130,(self.root.winfo_screenwidth()-120)//len(images)-16))
        for mode,im in images.items():
            card=ttk.Frame(row,padding=5);card.pack(side='left',anchor='n')
            preview=im.copy();preview.thumbnail((width,round(width*16/9)))
            pic=ImageTk.PhotoImage(preview);win.images.append(pic)
            ttk.Label(card,image=pic).pack()
            option=manifest['choices'][mode]
            ttk.Label(card,text=option['label'],font=('Microsoft YaHei UI',11,'bold')).pack(pady=(5,0))
            ttk.Label(card,text=f"照片占比 {option['coverage']:.0%}").pack()
            ttk.Label(card,text=f"主图最大：{'是' if option['lead_is_largest'] else '否'}").pack()
            ttk.Button(card,text='保留当前' if mode=='current' else '采用此版',command=lambda m=mode:choose(m)).pack(pady=5)
        if manifest['unavailable']:
            ttk.Label(body,text='不适用或重复的构图已隐藏。可保留当前版式。',style='Small.TLabel').pack(anchor='w',pady=(8,0))
        ttk.Button(body,text='取消，不修改任何内容',command=win.destroy).pack(anchor='e',pady=(8,0))
    def open_share(self):
        if not self.project or self.busy:return
        ShareDialog(self)
    def open_stickers(self):
        if not self.project or self.busy:return
        current=self.pages[self.i]
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle']
            or self.lead.get().split('  ',1)[0]!=next(s['id'] for s in current['slots'] if s['lead'])):
            return messagebox.showinfo('有未保存修改','先保存本页文案和主图，再添加贴纸。')
        StickerDialog(self)
    def open_pack(self):
        if not self.project or self.busy:return
        current=self.pages[self.i]
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle']
            or self.lead.get().split('  ',1)[0]!=next(s['id'] for s in current['slots'] if s['lead'])):
            return messagebox.showinfo('有未保存修改','先保存本页文案和主图，再对比组合风格。')
        project,index=self.project,self.i
        self.start('正在生成组合风格真实预览……',lambda:pack_editor.compare(project,index),
                   lambda result:pack_ui.show(self,project,index,result))
    def open_type(self):
        if not self.project or self.busy:return
        current=self.pages[self.i]
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle']
            or self.lead.get().split('  ',1)[0]!=next(s['id'] for s in current['slots'] if s['lead'])):
            return messagebox.showinfo('有未保存修改','先保存本页文案与主图，再设计文字。')
        TypeDialog(self)
    def open_crop(self):
        if not self.project or self.busy:return
        current=self.pages[self.i]
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle']
            or self.lead.get().split('  ',1)[0]!=next(s['id'] for s in current['slots'] if s['lead'])):
            return messagebox.showinfo('有未保存修改','先保存本页文案与主图，再裁剪照片。')
        CropDialog(self)
    def open_style(self):
        if not self.project or self.busy:return
        current=self.pages[self.i]
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle']
            or self.lead.get().split('  ',1)[0]!=next(s['id'] for s in current['slots'] if s['lead'])):
            return messagebox.showinfo('有未保存修改','先保存本页文案与主图，再修改相框字体。')
        StyleDialog(self)
    def open_quick(self):
        if not self.project or self.busy:return
        current=self.pages[self.i]
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle']
            or self.lead.get().split('  ',1)[0]!=next(s['id'] for s in current['slots'] if s['lead'])):
            return messagebox.showinfo('有未保存修改','先保存本页文案与主图，再精修照片。')
        QuickEdit(self)
    def quick_applied(self,pages,index,images,affected):
        self.pages=pages;self.refresh(index)
        if index+1 in images:
            im=images[index+1].copy();im.thumbnail((320,540))
            self.pic=ImageTk.PhotoImage(im);self.preview.configure(image=self.pic,text='')
        self.info.set('已更新第 '+ '、'.join(map(str,affected))+' 页；其它页及旧成品不变。')
    def undo_quick(self):
        if not self.project or self.busy:return
        current=self.pages[self.i]
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle']
            or self.lead.get().split('  ',1)[0]!=next(s['id'] for s in current['slots'] if s['lead'])):
            return messagebox.showinfo('有未保存修改','请先保存或放弃当前未保存文案。')
        p,i=self.project,self.i
        self.start('正在恢复最近精修前的草稿……',lambda:photo_edit.undo(p),
                   lambda pages:(setattr(self,'pages',pages),self.refresh(i)))
    def open_aspect(self):
        if not self.project or self.busy:return
        current=self.pages[self.i]
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle']
            or self.lead.get().split('  ',1)[0]!=next(s['id'] for s in current['slots'] if s['lead'])):
            return messagebox.showinfo('有未保存修改','先保存并预览本页，再导出其他比例。')
        project,index=self.project,self.i+1
        win=tk.Toplevel(self.root);win.title('独立比例导出 · 自动重排')
        win.transient(self.root);win.grab_set()
        body=ttk.Frame(win,padding=14);body.pack(fill='both',expand=True)
        ttk.Label(body,text='不裁切照片，不拉伸原海报。竖版原稿与成品保持不变。').pack(anchor='w')
        choice=tk.StringVar(value='3:4')
        combo=ttk.Combobox(body,textvariable=choice,values=list(aspect_export.RATIOS),state='readonly')
        combo.pack(anchor='w',pady=8)
        view=ttk.Label(body,text='选择比例后预览当前页',anchor='center')
        view.pack(fill='both',expand=True)
        status=tk.StringVar(value='3:4 / 4:5 / 1:1 · 全套九张独立存放')
        ttk.Label(body,textvariable=status,wraplength=490).pack(pady=5)
        buttons=ttk.Frame(body);buttons.pack(fill='x')
        accepted={}
        def invalidate(*_):
            accepted.clear();apply.configure(state='disabled')
            view.configure(image='',text='比例已改变，请重新预览。')
        def show(result,ratio):
            if not win.winfo_exists() or choice.get()!=ratio:return
            basis,im,report=result
            accepted.update(ratio=ratio,basis=basis)
            im.thumbnail((460,460));win.image=ImageTk.PhotoImage(im)
            view.configure(image=win.image,text='')
            status.set(f'{ratio} · {len(report["photos"])} 张照片 · 照片占比 {report["coverage"]:.0%} · 预览第{index}页'+'\n'+' '.join(report['warnings']))
            apply.configure(state='normal')
        def preview():
            if self.busy:return
            ratio=choice.get();invalidate()
            self.start('正在重排并验证当前页……',lambda:aspect_export.preview(project,index,ratio),
                       lambda result:show(result,ratio))
        def export():
            if self.busy or not accepted or accepted['ratio']!=choice.get():return
            if not messagebox.askyesno('确认独立导出','将按所选比例重新生成九页；过密或文字放不下时停止，不会删照片或覆盖旧成品。确认导出？',parent=win):return
            ratio,basis=accepted['ratio'],accepted['basis']
            win.destroy()
            def done(out):
                self.last_output=out
                with Image.open(out/'preview.png') as im:
                    im.thumbnail((400,540));self.pic=ImageTk.PhotoImage(im.copy())
                self.preview.configure(image=self.pic,text='');self.info.set(str(out))
                messagebox.showinfo('九图已导出',str(out/'png'))
            self.start('正在独立重排并导出九张……',lambda:aspect_export.export(project,ratio,basis),done)
        ttk.Button(buttons,text='预览所选比例',command=preview).pack(side='left')
        apply=ttk.Button(buttons,text='确认独立导出九张',state='disabled',command=export);apply.pack(side='right')
        combo.bind('<<ComboboxSelected>>',invalidate)

    def start_export(self):
        if not self.project:return
        if not messagebox.askyesno('确认全套成品','请确认九页文案、照片、日期与隐私均已检查。导出仅写入本地项目，不会发布。'):return
        p,i,t,s,lead=self.project,self.i,self.title.get(),self.subtitle.get(),self.lead.get().split('  ',1)[0]
        def worker():
            pages=edit_page(p,i,t,s,lead);out=nine.render(p,auto=True);return pages,out
        def done(result):
            self.pages,out=result;self.last_output=out;self.refresh(i)
            with Image.open(out/'preview.png') as im:
                im.thumbnail((320,540));self.pic=ImageTk.PhotoImage(im.copy())
            self.preview.configure(image=self.pic,text='');self.info.set(str(out))
            messagebox.showinfo('九图已导出',str(out/'png'))
        self.start('正在生成并验证9张成品……',worker,done)
    def open_visual_qa(self):
        if self.busy or not self.project:return
        current=self.pages[self.i]
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle'] or
            self.lead.get().split('  ',1)[0]!=next(s['id'] for s in current['slots'] if s['lead'])):
            return messagebox.showinfo('有未保存修改','请先保存当前文案与主图。')
        project=self.project
        def done(result):
            if self.project==project:VisualQADialog(self,result)
        self.start('正在逐页真实渲染和体检……',lambda:visual_qa.scan(project),done)
    def open_workbench(self):
        if self.busy:return
        if not self.project:return messagebox.showinfo("开始制作","先选择照片文件夹或 ZIP，生成草稿；再按向导补备注、策划故事和导出。")
        current=self.pages[self.i]
        if (self.title.get()!=current["title"] or self.subtitle.get()!=current["subtitle"]
            or self.lead.get().split("  ",1)[0]!=next(s["id"] for s in current["slots"] if s["lead"])):
            return messagebox.showinfo("有未保存修改","请先保存当前文案与主图。")
        project=self.project
        def done(status):
            if self.project==project:WorkbenchDialog(self,status)
        self.start("正在检查照片、故事依据和导出版本……",lambda:workbench.inspect(project),done)
    def open_batch_notes(self):
        if not self.project or self.busy:return
        current=self.pages[self.i]
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle']
            or self.lead.get().split('  ',1)[0]!=next(s['id'] for s in current['slots'] if s['lead'])):
            return messagebox.showinfo('有未保存修改','请先保存本页文案与主图。')
        BatchNotesDialog(self)
    def open_reviewer(self):
        if not self.project:return messagebox.showinfo('尚无项目','请先导入或打开项目。')
        if self.busy:return
        current=self.pages[self.i]
        lead=next(s['id'] for s in current['slots'] if s['lead'])
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle']
            or self.lead.get().split('  ',1)[0]!=lead):
            return messagebox.showinfo('有未保存修改','请先保存并预览本页，再打开照片审核。')
        dlg=PhotoReview(self.root,self.project,lambda:self.load(self.project,nine.read(self.project/'board_plan.json')))
        dlg.win.grab_set()
    def open_narrative(self):
        if not self.project or self.busy:return
        current=self.pages[self.i]
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle']
            or self.lead.get().split('  ',1)[0]!=next(s['id'] for s in current['slots'] if s['lead'])):
            return messagebox.showinfo('有未保存修改','先保存本页文案与主图，再进行叙事分组。')
        NarrativeDialog(self)
    def open_discoveries(self):
        if not self.project or self.busy:return
        current=self.pages[self.i]
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle']
            or self.lead.get().split('  ',1)[0]!=next(s['id'] for s in current['slots'] if s['lead'])):
            return messagebox.showinfo('有未保存修改','先保存文案与主图，再查看年度发现。')
        DiscoveryDialog(self)
    def open_story(self):
        if not self.project or self.busy:return
        current=self.pages[self.i]
        lead=next(s['id'] for s in current['slots'] if s['lead'])
        if (self.title.get()!=current['title'] or self.subtitle.get()!=current['subtitle']
            or self.lead.get().split('  ',1)[0]!=lead):
            return messagebox.showinfo('Unsaved page edits','Save the current page before opening story review.')
        dlg=StoryReview(self.root,self.project,lambda:self.load(self.project,nine.read(self.project/'board_plan.json')))
        dlg.win.grab_set()
    def open_output(self):
        if not self.project:return
        p=getattr(self,'last_output',None) or latest_export(self.project)
        if not p:return messagebox.showinfo('尚无成品','先确认并导出九图。')
        if sys.platform=='win32':os.startfile(p/'png')
        else:messagebox.showinfo('成品路径',str(p/'png'))

if __name__=='__main__':
    root=tk.Tk();Studio(root);root.mainloop()
