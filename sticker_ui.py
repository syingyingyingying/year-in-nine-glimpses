"""Contextual local marks; actual page preview and explicit application."""
import tkinter as tk
from tkinter import ttk
from PIL import ImageTk
import sticker_editor
import stickers


class StickerDialog:
    def __init__(self,studio):
        self.studio=studio;self.project=studio.project;self.index=studio.i
        self.page=studio.pages[self.index];self.win=tk.Toplevel(studio.root)
        self.win.title('情境贴纸 · 自动避让照片');self.win.transient(studio.root);self.win.grab_set()
        body=ttk.Frame(self.win,padding=12);body.pack()
        left=ttk.Frame(body,padding=8);left.pack(side='left',anchor='n')
        right=ttk.Frame(body,padding=8);right.pack(side='left')
        self.kinds={v:k for k,v in stickers.KINDS.items()}
        self.anchors={v:k for k,v in stickers.ANCHORS.items()}
        self.kind=tk.StringVar(value=next(iter(self.kinds)))
        self.anchor=tk.StringVar(value=next(iter(self.anchors)))
        self.size=tk.StringVar(value='72');self.manifest=None;self.revision=0
        for label,var,vals in [('选择情境贴纸',self.kind,self.kinds),('大致位置',self.anchor,self.anchors),('大小（px）',self.size,['36','48','60','72','84','96','112'])]:
            ttk.Label(left,text=label).pack(anchor='w')
            ttk.Combobox(left,textvariable=var,values=list(vals),state='readonly',width=26).pack(fill='x',pady=(2,8))
        ttk.Button(left,text='预览添加',command=lambda:self.preview('add'),style='Accent.TButton').pack(fill='x',pady=3)
        ttk.Label(left,text='本页已有贴纸（最多6枚）').pack(anchor='w',pady=(10,4))
        self.list=tk.Listbox(left,height=6,exportselection=False,width=28);self.list.pack(fill='x')
        for i,s in enumerate(self.page.get('stickers',[]),1):
            self.list.insert('end',f'{i:02}  {stickers.KINDS[s["kind"]]} · {stickers.ANCHORS[s["anchor"]]}')
        ttk.Button(left,text='预览移除选中贴纸',command=lambda:self.preview('remove')).pack(fill='x',pady=4)
        ttk.Button(left,text='预览清空贴纸',command=lambda:self.preview('clear')).pack(fill='x',pady=4)
        self.confirm=ttk.Button(left,text='确认应用',command=self.apply,state='disabled');self.confirm.pack(fill='x',pady=6)
        self.info=ttk.Label(left,text='实际位置由排版空间决定；不会遮住照片或文字。',wraplength=270)
        self.info.pack(anchor='w',pady=5)
        self.picture=ttk.Label(right,text='先选择贴纸并预览',anchor='center');self.picture.pack()
        for v in (self.kind,self.anchor,self.size):v.trace_add('write',lambda *_:self.changed())
        self.list.bind('<<ListboxSelect>>',lambda _:self.changed())
    def changed(self):
        self.revision+=1;self.manifest=None;self.confirm.configure(state='disabled')
    def preview(self,action):
        if self.studio.busy:return
        op=dict(page=self.index+1,action=action)
        if action=='add':op['sticker']=dict(kind=self.kinds[self.kind.get()],anchor=self.anchors[self.anchor.get()],size=int(self.size.get()))
        if action=='remove':
            selected=self.list.curselection()
            if not selected:return
            op['index']=selected[0]
        self.changed();revision=self.revision
        self.studio.start('正在寻找安全留白并渲染贴纸……',lambda:sticker_editor.preview(self.project,op),lambda result:self.result(result,revision))
    def result(self,result,revision):
        if not self.win.winfo_exists() or revision!=self.revision:return
        m,im,_=result;self.manifest=m;self.im=im;thumb=im.copy();thumb.thumbnail((330,530))
        self.pic=ImageTk.PhotoImage(thumb);self.picture.configure(image=self.pic,text='')
        self.info.configure(text=f'当前预览 {len(m["stickers"])} 枚，全部避让照片、标题和批注。\n'+' '.join(m['warnings']))
        self.confirm.configure(state='normal')
    def apply(self):
        if not self.manifest or self.studio.busy:return
        m=self.manifest;im=self.im;self.win.destroy()
        self.studio.start('正在核对并保存贴纸……',lambda:sticker_editor.apply(self.project,m),
                          lambda pages:self.studio.quick_applied(pages,self.index,{self.index+1:im},[self.index+1]))
