"""Photo-led, optional prompts. User explicitly chooses relevant images."""
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import ImageTk
import recap
import recap_interview
import recap_draft
import review


class InterviewDialog:
    def __init__(self,parent):
        self.parent=parent;self.project=parent.project
        self.data=recap_interview.prompts(self.project,parent.input())
        _,assets,_=recap.snapshot(self.project);self.assets={a['id']:a for a in assets}
        self.resume=parent.pending
        if self.resume:
            # Resume independent of later date changes or prompt ordering.
            self.data['prompts'].insert(0,dict(kind=self.resume.get('kind','open'),title='继续上次没说完的话',question='上次的文字和照片选择都还在，可以继续补充。',photo_ids=self.resume.get('photo_ids',[])[:8],all_photo_ids=[],group_size=0))
        self.loading=True;self.i=0;self.win=tk.Toplevel(parent.win);self.win.title('回忆访谈 · 从照片里找故事')
        self.win.transient(parent.win);self.win.grab_set();self.win.protocol('WM_DELETE_WINDOW',self.close)
        body=ttk.Frame(self.win,padding=14);body.pack(fill='both',expand=True)
        self.title=ttk.Label(body,text='',font=('Microsoft YaHei UI',16,'bold'));self.title.pack(anchor='w')
        self.question=ttk.Label(body,text='',wraplength=660);self.question.pack(anchor='w',pady=5)
        self.photo_frame=ttk.Frame(body);self.photo_frame.pack(fill='x')
        ttk.Label(body,text='如果某些照片确实与这段话有关，再勾选；不勾也可以。',style='Small.TLabel').pack(anchor='w',pady=4)
        buttons=ttk.Frame(body);buttons.pack(fill='x')
        self.allbtn=ttk.Button(buttons,text='这些缩略图都有关',command=self.select_all);self.allbtn.pack(side='left')
        self.group_btn=ttk.Button(buttons,text='明确关联整组',command=self.select_group);self.group_btn.pack(side='left',padx=5)
        self.browse_btn=ttk.Button(buttons,text='从全部照片选择',command=self.browse);self.browse_btn.pack(side='left')
        self.link_label=ttk.Label(body,text='',style='Small.TLabel');self.link_label.pack(anchor='w')
        self.answer=tk.Text(body,width=70,height=5,wrap='word',bg='#fffdf6');self.answer.pack(fill='x',pady=6)
        row=ttk.Frame(body);row.pack(fill='x')
        ttk.Button(row,text='下一题（保留已写文字）',command=self.skip).pack(side='left')
        ttk.Button(row,text='完成访谈，预览礼物',command=self.finish).pack(side='right',padx=5)
        ttk.Button(row,text='记下这段话',style='Accent.TButton',command=self.record).pack(side='right')
        self.answer.bind('<<Modified>>',self.edited)
        self.show()
    def show(self):
        self.loading=True
        self.answer.delete('1.0','end')
        for w in self.photo_frame.winfo_children():w.destroy()
        self.selected={};self.pics=[];self.group_ids=None;self.link_label.configure(text='')
        if self.i>=len(self.data['prompts']):
            self.title.configure(text='已经有了自己的故事');self.question.configure(text='回到自由成册，继续写也可以；满意就预览。')
            self.group_btn.configure(state='disabled');self.allbtn.configure(state='disabled');self.browse_btn.configure(state='disabled');self.answer.configure(state='disabled');self.loading=False;self.answer.edit_modified(False);return
        p=self.data['prompts'][self.i]
        self.title.configure(text=f"{self.i+1}/{len(self.data['prompts'])}  {p['title']}");self.question.configure(text=p['question'])
        linked={k for m in self.parent.memories for k in m['photo_ids']}
        ids=[k for k in p['photo_ids'] if k not in linked]
        self.group_btn.configure(state='normal' if p['kind'] in ('time','note') and any(k not in linked for k in p['all_photo_ids']) else 'disabled')
        self.allbtn.configure(state='normal' if ids else 'disabled')
        self.browse_btn.configure(state='disabled' if p['kind']=='reflection' else 'normal')
        for i,k in enumerate(ids):
            try:
                im=review.load_photo(self.project,self.assets[k]);im.thumbnail((76,92))
                pic=ImageTk.PhotoImage(im);self.pics.append(pic)
                v=tk.BooleanVar(value=False);self.selected[k]=v
                col=ttk.Frame(self.photo_frame);col.grid(row=i//8,column=i%8,padx=3)
                ttk.Label(col,image=pic).pack();ttk.Checkbutton(col,text=k,variable=v,command=self.manual_selection).pack()
            except (OSError,ValueError,KeyError):continue
        if self.i==0 and self.resume:
            self.answer.insert('1.0',self.resume.get('text',''));self.picked(self.resume.get('photo_ids',[]))
        self.answer.edit_modified(False);self.loading=False;self.store_pending()
    def edited(self,event):
        if self.answer.edit_modified():
            self.answer.edit_modified(False);self.store_pending()
    def selected_ids(self):
        return self.group_ids if self.group_ids is not None else [k for k,v in self.selected.items() if v.get()]
    def store_pending(self):
        if self.loading or self.i>=len(self.data['prompts']):return True
        self.parent.pending=recap_draft.pending_answer(self.data['prompts'][self.i]['kind'],self.answer.get('1.0','end-1c'),self.selected_ids())
        return self.parent.persist()
    def manual_selection(self):
        outside=set(self.group_ids or [])-set(self.selected)
        self.group_ids=sorted(outside|{k for k,v in self.selected.items() if v.get()})
        self.link_label.configure(text=f"将关联 {len(self.group_ids)} 张已选照片");self.store_pending()
    def browse(self):
        if self.i>=len(self.data['prompts']):return
        PhotoPicker(self.win,self.parent,self.selected_ids(),self.picked)
    def picked(self,ids):
        self.group_ids=ids
        for k,v in self.selected.items():v.set(k in ids)
        self.link_label.configure(text=f"本人已选择关联 {len(ids)} 张照片");self.store_pending()

    def select_all(self):
        for v in self.selected.values():v.set(True)
        self.manual_selection()
    def select_group(self):
        if self.i>=len(self.data['prompts']):return
        p=self.data['prompts'][self.i]
        if p['kind'] not in ('time','note'):return
        linked={k for m in self.parent.memories for k in m['photo_ids']}
        ids=[k for k in p['all_photo_ids'] if k not in linked]
        if not ids:return
        if not messagebox.askyesno('确认关联整组',f'你确认这 {len(ids)} 张有相同时间或已有说明的照片都与即将写下的回忆有关？没有展示的照片也会关联。',parent=self.win):return
        for k,v in self.selected.items():v.set(k in ids)
        self.group_ids=ids;self.link_label.configure(text=f'本人已确认关联整组 {len(ids)} 张照片；可手动取消');self.store_pending()

    def record(self):
        if self.i>=len(self.data['prompts']):return
        answer=self.answer.get('1.0','end-1c').strip()
        if not answer:return messagebox.showinfo('可以跳过','不想回答这个问题也没关系。',parent=self.win)
        p=self.data['prompts'][self.i]
        if p['kind']=='reflection':
            box=self.parent.fields['reflection']
            if box.get('1.0','end-1c').strip():box.insert('end','\n')
            box.insert('end',answer)
        else:
            ids=self.group_ids if self.group_ids is not None else [k for k,v in self.selected.items() if v.get()]
            linked={k for m in self.parent.memories for k in m['photo_ids']}
            if linked.intersection(ids):return messagebox.showinfo('已有回忆','所选照片已关联其他回忆，请取消重复关联。',parent=self.win)
            self.parent.memories.append(dict(title='',text=answer,photo_ids=ids))
        self.parent.pending=None;self.parent.memory_changed();self.next()
    def skip(self):
        if self.answer.get('1.0','end-1c').strip():return self.record()
        self.parent.pending=None;self.parent.persist();self.next()
    def next(self):
        self.i+=1;self.show()
    def close(self):
        if not self.store_pending() and not messagebox.askyesno('草稿未保存','无法保存这段话。确认仍要关闭访谈吗？原话暂留在主窗口内存中。',parent=self.win):return False
        self.win.destroy()
        if self.parent.win.winfo_exists():self.parent.win.grab_set()
        return True
    def finish(self):
        if self.answer.get('1.0','end-1c').strip() and self.i<len(self.data['prompts']):
            self.record()
            if self.answer.get('1.0','end-1c').strip():return
        if self.close():self.parent.preview()


class PhotoPicker:
    """Paged thumbnails from the actual selected date scope; no inferred links."""
    PAGE=12
    def __init__(self,owner,parent,current,callback,exclude_memory=None):
        self.owner=owner;self.parent=parent;self.project=parent.project;self.callback=callback
        _,assets,board=recap.snapshot(self.project)
        raw=self.parent.input();rows,_,_=recap._period_filter(recap._select(assets,board),raw)
        used={k for j,m in enumerate(self.parent.memories) if j!=exclude_memory for k in m['photo_ids']}
        self.rows=[a for a in rows if a['id'] not in used]
        self.ids={a['id'] for a in self.rows}
        self.selection=set(current)&self.ids;self.outside=set(current)-self.ids;self.index=0
        self.win=tk.Toplevel(owner);self.win.title('选真正与这段话有关的照片')
        self.win.transient(owner);self.win.grab_set();self.win.protocol('WM_DELETE_WINDOW',self.close)
        body=ttk.Frame(self.win,padding=12);body.pack()
        self.status=ttk.Label(body,text='');self.status.pack(anchor='w')
        self.grid=ttk.Frame(body);self.grid.pack()
        row=ttk.Frame(body);row.pack(fill='x',pady=6)
        ttk.Button(row,text='上一页',command=lambda:self.turn(-1)).pack(side='left')
        ttk.Button(row,text='下一页',command=lambda:self.turn(1)).pack(side='left')
        ttk.Button(row,text='取消',command=self.close).pack(side='right')
        ttk.Button(row,text='不关联照片',command=self.clear).pack(side='right',padx=5)
        ttk.Button(row,text='确认关联这些照片',style='Accent.TButton',command=self.confirm).pack(side='right',padx=5)
        self.show()
    def show(self):
        for w in self.grid.winfo_children():w.destroy()
        self.pics=[]
        for i,a in enumerate(self.rows[self.index*self.PAGE:(self.index+1)*self.PAGE]):
            k=a['id'];cell=ttk.Frame(self.grid,padding=4);cell.grid(row=i//4,column=i%4)
            try:
                im=review.load_photo(self.project,a);im.thumbnail((130,106))
                pic=ImageTk.PhotoImage(im);self.pics.append(pic);ttk.Label(cell,image=pic).pack()
            except (OSError,ValueError,KeyError):ttk.Label(cell,text='照片不可读').pack()
            v=tk.BooleanVar(value=k in self.selection)
            ttk.Checkbutton(cell,text=k,variable=v,command=lambda k=k,v=v:self.toggle(k,v.get())).pack()
        self.update()
    def update(self):
        total=max(1,(len(self.rows)+self.PAGE-1)//self.PAGE)
        self.status.configure(text=f'第 {self.index+1}/{total} 页 · 可用 {len(self.rows)} 张 · 已明确选择 {len(self.selection)} 张'+(f' · 当前范围外保留 {len(self.outside)} 张' if self.outside else ''))
    def toggle(self,k,on):
        if on:self.selection.add(k)
        else:self.selection.discard(k)
        self.update()
    def turn(self,n):
        self.index=max(0,min(self.index+n,max(0,(len(self.rows)-1)//self.PAGE)));self.show()
    def confirm(self):
        self.callback(sorted(self.selection|self.outside));self.close()
    def clear(self):
        self.callback([]);self.close()
    def close(self):
        self.win.destroy()
        if self.owner.winfo_exists():self.owner.grab_set()
