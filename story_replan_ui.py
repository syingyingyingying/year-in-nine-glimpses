"""Whole-story rearrangement, with explicit page eligibility and visual review."""
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import ImageTk
import story_replan
import story


class StoryReplanDialog:
    def __init__(self,dialog):
        self.dialog=dialog;self.studio=dialog.studio;self.project=dialog.project
        self.voice=dialog.voices[dialog.voice.get()];self.hemi=dialog.hemis[dialog.hemi.get()]
        self.focus=dialog.focuses[dialog.focus.get()]
        _,pages,self.basis=story.state(self.project)
        self.win=tk.Toplevel(dialog.win);self.win.title('按故事重新选片 · 保留原照片')
        self.win.transient(dialog.win);self.win.grab_set();self.win.protocol('WM_DELETE_WINDOW',self.close)
        self.rev=0;self.result=None
        body=ttk.Frame(self.win,padding=12);body.pack(fill='both',expand=True)
        left=ttk.Frame(body);left.pack(side='left',anchor='n',padx=(0,12))
        right=ttk.Frame(body);right.pack(side='left',anchor='n')
        ttk.Label(left,text='勾选允许交换照片的页面；主图、锁页、优先照片保留。已有精修页不动。',wraplength=340).pack(anchor='w')
        self.checks={};self.enabled=[]
        for n,p in enumerate(pages,1):
            reason=story_replan.protected(p,n);v=tk.BooleanVar(value=False);self.checks[n]=v
            if not reason:self.enabled.append(n)
            label=f'{n:02d}｜{p["title"]}'+(f'（{reason}）' if reason else '')
            ttk.Checkbutton(left,text=label,variable=v,state='disabled' if reason else 'normal',
                            command=self.changed).pack(anchor='w',pady=1)
        box=ttk.Frame(left);box.pack(fill='x',pady=4)
        ttk.Button(box,text='全选可重排页',command=lambda:self.select_all(True)).pack(side='left')
        ttk.Button(box,text='取消全选',command=lambda:self.select_all(False)).pack(side='left')
        ttk.Label(left,text='同页数量不变，说明跟随原照片。预览中展示新旧标题；确认前草稿不变。',wraplength=340).pack(anchor='w')
        ttk.Button(left,text='生成新旧对比',command=self.preview,style='Accent.TButton').pack(fill='x',pady=5)
        self.summary=ttk.Label(left,text='请选择至少两页。',wraplength=340);self.summary.pack(anchor='w')
        self.list=tk.Listbox(left,height=5,width=36,exportselection=False);self.list.pack(fill='x',pady=4)
        self.list.bind('<<ListboxSelect>>',self.show_page)
        self.detail=ttk.Label(left,text='',wraplength=340);self.detail.pack(anchor='w')
        self.apply_btn=ttk.Button(left,text='确认整次交换与标题更新',state='disabled',command=self.apply);self.apply_btn.pack(fill='x',pady=5)
        self.before=ttk.Label(right,text='当前页');self.before.grid(row=1,column=0,padx=5)
        self.after=ttk.Label(right,text='建议页');self.after.grid(row=1,column=1,padx=5)
        ttk.Label(right,text='当前').grid(row=0,column=0);ttk.Label(right,text='重排建议').grid(row=0,column=1)
    def close(self):
        self.win.destroy()
        if self.dialog.win.winfo_exists():self.dialog.win.grab_set()
    def changed(self):
        self.rev+=1;self.result=None;self.apply_btn.configure(state='disabled')
        self.list.delete(0,'end');self.summary.configure(text='选择已变化，请重新预览。')
        self.detail.configure(text='');self.before.configure(image='',text='当前页');self.after.configure(image='',text='建议页')
    def select_all(self,on):
        for n in self.enabled:self.checks[n].set(on)
        self.changed()
    def preview(self):
        if self.studio.busy:return
        ids=[n for n in self.enabled if self.checks[n].get()]
        if len(ids)<2:return messagebox.showinfo('请选择','至少两页才可以交换照片。',parent=self.win)
        if story.state(self.project)[2]!=self.basis:return messagebox.showinfo('草稿变化','请重新打开策划。',parent=self.win)
        self.changed();rev=self.rev
        self.studio.start('正在核验故事证据、交换和真实排版……',
            lambda:story_replan.preview(self.project,ids,self.voice,self.hemi,self.focus),
            lambda result:self.show(result,rev))
    def show(self,result,rev):
        if not self.win.winfo_exists() or self.rev!=rev:return
        self.result=result
        p=result[0]['plan'];self.summary.configure(text=f"{p['moved']} 张照片交换位置，{p['photo_count']} 张全部保留；{len(p['affected'])} 页变化。")
        for r in p['rows']:
            self.list.insert('end',f"{r['page']:02d}｜{r['label']} 依据 {r['before_hits']}→{r['after_hits']}")
        self.list.selection_set(0);self.show_page();self.apply_btn.configure(state='normal')
    def show_page(self,*_):
        sel=self.list.curselection()
        if not self.result or not sel:return
        manifest,old,new,_=self.result;r=manifest['plan']['rows'][sel[0]];n=r['page'];self.pics=[]
        self.detail.configure(text=f"当前：{r['old_title']} / {r['old_subtitle']}\n建议：{r['title']} / {r['subtitle']}\n迁入 {len(r['arrived'])} 张，迁出 {len(r['departed'])} 张；本页数量 {r['count']} 不变。")
        for label,im in ((self.before,old[n]),(self.after,new[n])):
            p=im.copy();p.thumbnail((265,480));photo=ImageTk.PhotoImage(p)
            self.pics.append(photo);label.configure(image=photo,text='')
    def apply(self):
        if not self.result or self.studio.busy:return
        manifest=self.result[0];ids=manifest['plan']['affected']
        self.win.destroy();self.dialog.win.destroy()
        def done(result):
            pages,images=result;self.studio.quick_applied(pages,ids[0]-1,images,ids)
        self.studio.start('正在复核并保存可撤回的重排……',lambda:story_replan.apply(self.project,manifest),done)
