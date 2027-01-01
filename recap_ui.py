"""A short user-led interview, one automatic flexible keepsake preview."""
import os
import sys
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import ImageTk
import recap
import recap_draft
from recap_interview_ui import InterviewDialog,PhotoPicker


class RecapDialog:
    def __init__(self,studio,project):
        self.studio=studio;self.project=project;self.manifest=None;self.images={};self.memories=[];self.pending=None;self._loading=True;self._draft_error=False
        self.win=tk.Toplevel(studio.root);self.win.title('YING · 把自己的故事变成一份礼物')
        self.win.transient(studio.root);self.win.grab_set();self.win.protocol('WM_DELETE_WINDOW',self.close)
        body=ttk.Frame(self.win,padding=14);body.pack(fill='both',expand=True)
        left=ttk.Frame(body);left.pack(side='left',anchor='n',padx=(0,14))
        right=ttk.Frame(body);right.pack(side='left',anchor='n')
        ttk.Label(left,text='先讲你的故事，设计交给 YING',font=('Microsoft YaHei UI',16,'bold')).pack(anchor='w')
        ttk.Label(left,text='不用逐张写说明，也不必凑九张。随便讲几句，空着的地方不编造。',wraplength=420).pack(anchor='w',pady=5)
        top=ttk.Frame(left);top.pack(fill='x')
        self.scope_map={'年度':'year','季度':'quarter','月度':'month','一次旅行':'trip','任意回忆':'free'}
        self.look_map={v:k for k,v in recap.LOOKS.items()}
        self.scope=tk.StringVar(value='年度');self.look=tk.StringVar(value=next(iter(self.look_map)))
        self.count=tk.StringVar(value='自动');self.title=tk.StringVar()
        self.period_start=tk.StringVar();self.period_end=tk.StringVar();self.include_undated=tk.BooleanVar(value=True)
        for j,(label,var,values) in enumerate((('范围',self.scope,list(self.scope_map)),('张数',self.count,['自动']+[str(i) for i in range(1,25)]),('视觉感受',self.look,list(self.look_map)))):
            ttk.Label(top,text=label).grid(row=0,column=j,sticky='w')
            box=ttk.Combobox(top,textvariable=var,values=values,state='readonly',width=12);box.grid(row=1,column=j,padx=(0,5),pady=3)
        period=ttk.Frame(left);period.pack(fill='x',pady=3)
        ttk.Label(period,text='日期范围可选：').pack(side='left')
        ttk.Entry(period,textvariable=self.period_start,width=12).pack(side='left')
        ttk.Label(period,text=' 至 ').pack(side='left')
        ttk.Entry(period,textvariable=self.period_end,width=12).pack(side='left')
        ttk.Checkbutton(left,text='日期范围内保留时间未知的照片（可选）',variable=self.include_undated,command=self.changed).pack(anchor='w')
        ttk.Label(left,text='如 2026-11 或 2026-11-28；留空用全部已选素材。',style='Small.TLabel').pack(anchor='w')
        ttk.Label(left,text='给这段日子起个名字（可选）').pack(anchor='w')
        ttk.Entry(left,textvariable=self.title).pack(fill='x',pady=(2,5))
        interview=ttk.Frame(left);interview.pack(fill='x',pady=4)
        ttk.Button(interview,text='跟着照片聊几句（推荐）',style='Accent.TButton',command=self.open_interview).pack(side='left')
        ttk.Button(interview,text='我的回答',command=self.manage).pack(side='left',padx=5)
        self.memory_label=ttk.Label(left,text='尚未记录照片回忆，也可以直接自由讲述。',wraplength=420);self.memory_label.pack(anchor='w')
        self.fields={}
        for key,label,prompt,height in [
            ('timeline','经历了什么？','可以直接讲，或每行写“3月：……”“6月12日：……”；只知道大概时间也可以。',6),
            ('highlights','最想记住的人或事？','一场相聚、一顿饭、一个第一次，随便写，不需要格式。',3),
            ('reflection','这一段时间，你有什么感受？','想对自己说的话、变化、遗憾或开心，都由你自己写。',3),
        ]:
            ttk.Label(left,text=label,font=('Microsoft YaHei UI',11,'bold')).pack(anchor='w')
            ttk.Label(left,text=prompt,wraplength=420,style='Small.TLabel').pack(anchor='w')
            box=tk.Text(left,height=height,width=48,wrap='word',bg='#fffdf6',relief='flat')
            box.pack(fill='x',pady=(2,6));self.fields[key]=box
        ttk.Button(left,text='自动设计我的回忆册',style='Accent.TButton',command=self.preview).pack(fill='x',pady=4)
        self.info=ttk.Label(left,text='先讲故事，再预览每张真实作品，满意才保存。',wraplength=420);self.info.pack(anchor='w')
        self.save_btn=ttk.Button(left,text='保存这份回忆册',command=self.save,state='disabled');self.save_btn.pack(fill='x',pady=5)
        ttk.Label(right,text='真实回忆册预览',font=('Microsoft YaHei UI',12,'bold')).pack(anchor='w')
        self.chooser=ttk.Combobox(right,state='readonly',width=30);self.chooser.pack(fill='x',pady=4)
        self.chooser.bind('<<ComboboxSelected>>',self.show_page)
        self.picture=ttk.Label(right,text='作品将在这里出现');self.picture.pack()
        self.detail=ttk.Label(right,text='',wraplength=330);self.detail.pack(anchor='w',pady=4)
        self.draft_status=ttk.Label(left,text='私人草稿保存在当前项目中。',wraplength=420);self.draft_status.pack(anchor='w')
        self.restore()
        for v in (self.scope,self.count,self.look,self.title,self.period_start,self.period_end):v.trace_add('write',lambda *_:self.changed())
        for box in self.fields.values():
            box.edit_modified(False);box.bind('<<Modified>>',self.edited)
        self._loading=False
    def open_interview(self):
        if self.studio.busy:return
        try:InterviewDialog(self)
        except (ValueError,KeyError,OSError) as e:messagebox.showerror('无法打开回忆',str(e),parent=self.win)
    def memory_changed(self):
        n=sum(len(m['photo_ids']) for m in self.memories)
        self.memory_label.configure(text=f'已记录 {len(self.memories)} 段本人回忆，明确关联 {n} 张照片。')
        self.changed()
    def restore(self):
        try:data=recap_draft.read(self.project)
        except (ValueError,OSError) as e:
            self._draft_error=True;self.draft_status.configure(text='旧草稿无法读取，原文件保留：'+str(e));return
        if not data:return
        raw=data['story']
        self.scope.set(next((k for k,v in self.scope_map.items() if v==raw.get('scope')),self.scope.get()))
        self.look.set(next((k for k,v in self.look_map.items() if v==raw.get('look')),self.look.get()))
        self.count.set('自动' if raw.get('count','auto')=='auto' else str(raw['count']))
        for k in ('title','period_start','period_end'):getattr(self,k).set(raw.get(k,''))
        self.include_undated.set(raw.get('include_undated',True))
        self.memories=raw.get('memories',[]);self.pending=data.get('pending')
        for k,box in self.fields.items():box.insert('1.0',raw.get(k,''))
        self.memory_changed();self.draft_status.configure(text='已恢复私人草稿。'+(' 有一段未完成访谈，点击跟着照片聊几句继续。' if self.pending else ''))
    def persist(self):
        if self._loading:return True
        if self._draft_error:return False
        try:
            recap_draft.write(self.project,self.raw_input(),self.pending)
            self.draft_status.configure(text='草稿已保存在本地。'+(' 未完成访谈也已保存。' if self.pending else ''));return True
        except (ValueError,OSError) as e:self.draft_status.configure(text='草稿未能保存：'+str(e));return False
    def close(self):
        if not self.persist() and not messagebox.askyesno('草稿未保存','无法保存草稿。确认仍要关闭并放弃本次尚未保存的输入吗？',parent=self.win):return
        self.win.destroy()
    def manage(self):
        if self.studio.busy:return
        if not self.memories:return messagebox.showinfo('我的回答','暂时还没有照片回忆。',parent=self.win)
        win=tk.Toplevel(self.win);win.title('查看与修改我的回忆');win.transient(self.win);win.grab_set()
        body=ttk.Frame(win,padding=12);body.pack(fill='both',expand=True)
        listing=tk.Listbox(body,width=46,height=8,exportselection=False);listing.pack(fill='x')
        box=tk.Text(body,width=46,height=6,wrap='word');box.pack(fill='x',pady=4)
        info=ttk.Label(body,text='',wraplength=420);info.pack(anchor='w')
        active=[None]
        def retain_edit():
            i=active[0];value=box.get('1.0','end-1c').strip()
            if i is not None and i<len(self.memories) and value and value!=self.memories[i]['text']:
                self.memories[i]['text']=value;self.memory_changed()
        def choose(*_):
            if not listing.curselection():return
            retain_edit();active[0]=listing.curselection()[0]
            m=self.memories[active[0]]
            box.delete('1.0','end');box.insert('end',m['text'])
            info.configure(text='已关联照片：'+('、'.join(m['photo_ids']) or '无，作为本人原话'))
        def refresh(index=0):
            active[0]=None
            listing.delete(0,'end')
            for m in self.memories:listing.insert('end',f"{len(m['photo_ids'])}张 · {m['text'][:25]}")
            if self.memories:listing.selection_set(min(index,len(self.memories)-1));choose()
            else:box.delete('1.0','end');info.configure(text='没有更多回忆')
        def update():
            if not listing.curselection():return
            value=box.get('1.0','end-1c').strip()
            if not value:return messagebox.showinfo('请填写','可删除此段，或保留一段原话。',parent=win)
            i=listing.curselection()[0];self.memories[i]['text']=value;self.memory_changed();refresh(i)
        def relink():
            if not listing.curselection():return
            i=listing.curselection()[0]
            # Preserve text being edited before opening the photo picker.
            value=box.get('1.0','end-1c').strip()
            if value:self.memories[i]['text']=value;self.memory_changed()
            def done(ids):
                self.memories=recap_draft.change_links(self.memories,i,ids);self.memory_changed();refresh(i)
            PhotoPicker(win,self,self.memories[i]['photo_ids'],done,exclude_memory=i)
        def remove():
            if listing.curselection():self.memories.pop(listing.curselection()[0]);self.memory_changed();refresh()
        def close():
            retain_edit();win.destroy()
            if self.win.winfo_exists():self.win.grab_set()
        listing.bind('<<ListboxSelect>>',choose)
        t=ttk.Frame(body);t.pack(fill='x')
        ttk.Button(t,text='保存这段原话',command=update).pack(side='left')
        ttk.Button(t,text='更换关联照片',command=relink).pack(side='left',padx=5)
        ttk.Button(t,text='移除这段回忆',command=remove).pack(side='left',padx=5)
        ttk.Button(t,text='返回',command=close).pack(side='right')
        win.protocol('WM_DELETE_WINDOW',close);refresh()
    def edited(self,event):
        if event.widget.edit_modified():
            event.widget.edit_modified(False);self.changed()
    def changed(self):
        if self._loading:return
        self.persist();self.manifest=None;self.images={};self.save_btn.configure(state='disabled')
        self.picture.configure(image='',text='故事或设置已变化，请重新预览')
        self.detail.configure(text='')
    def raw_input(self):
        return dict(scope=self.scope_map[self.scope.get()],look=self.look_map[self.look.get()],
            count='auto' if self.count.get()=='自动' else int(self.count.get()),title=self.title.get(),
            period_start=self.period_start.get(),period_end=self.period_end.get(),include_undated=self.include_undated.get(),memories=self.memories,
            **{k:v.get('1.0','end-1c') for k,v in self.fields.items()})
    def input(self):
        return recap.normalize_input(self.raw_input())
    def preview(self):
        if self.studio.busy:return
        if self.pending and self.pending.get('text','').strip():
            if messagebox.askyesno('还有一段未完成的回忆','要继续写完它再预览吗？选否只预览已记录的内容，未完成原话仍留在草稿。',parent=self.win):return self.open_interview()
        try:raw=self.input()
        except ValueError as e:return messagebox.showinfo('检查输入',str(e),parent=self.win)
        self.changed()
        self.studio.start('正在根据本人原话及已确认照片真实渲染回忆册……',lambda:recap.preview(self.project,raw),self.result)
    def result(self,result):
        if not self.win.winfo_exists():return
        m,images=result
        if self.input()!=m['story']:return
        self.manifest=m;self.images=images
        self.chooser['values']=[f'{r["page"]:02d}｜{r["title"][:18]}' for r in m['details']]
        self.chooser.current(0);self.show_page()
        extras=len(m['unplaced_timeline'])+len(m['unused_highlights'])
        self.info.configure(text=f"{m['selected']} 张照片 → {m['page_count']} 张回忆成品；{m['matched_photo_count']} 张有依据关联故事（其中 {m['owner_link_count']} 张本人亲自关联）。{(' 范围筛除 '+str(m['range_excluded'])+' 张；保留时间未知 '+str(m['undated_kept'])+' 张。') if m['story']['period_start'] or m['story']['period_end'] else ''}"+(f" {extras} 条原话未进入图面，完整保留在私人故事文件；可增张数。"
            if extras else " 原话完整留存，感受不由程序代写。")+(f" {len(m['missing_memory_ids'])} 张关联照片不在当前范围，原话仍保留。" if m['missing_memory_ids'] else "")+(f" {len(m['small_photo_warning_pages'])} 页有小图提醒，可选更多张数。" if m['small_photo_warning_pages'] else ""))
        self.save_btn.configure(state='normal')
    def show_page(self,*_):
        if not self.manifest:return
        n=self.chooser.current()+1
        if n not in self.images:return
        im=self.images[n].copy();im.thumbnail((340,540))
        self.pic=ImageTk.PhotoImage(im);self.picture.configure(image=self.pic,text='')
        row=self.manifest['details'][n-1]
        self.detail.configure(text=f"{row['photo_count']} 张 · {len(row['matched_photo_ids'])} 张有依据的对应\n"+(row['source'] or '没有依据的部分只使用中性照片说明')+
            (f"\n{len(row['display_excerpts'])} 处展示文字因长度或字体调整，完整原文仍保留" if row['display_excerpts'] else ''))
    def save(self):
        if self.studio.busy or not self.manifest:return
        if self.input()!=self.manifest['story']:return messagebox.showinfo('故事变化','请重新预览。',parent=self.win)
        m=self.manifest
        def done(out):
            if self.win.winfo_exists():
                self.info.configure(text=f"已保存 {m['page_count']} 张回忆册 · {out}")
                self.save_btn.configure(state='disabled')
                if sys.platform=='win32':os.startfile(out/'png')
                else:messagebox.showinfo('新回忆册已保存',str(out/'png'),parent=self.win)
        self.studio.start('正在复核成品并保存独立回忆册……',lambda:recap.save(self.project,m),done)
