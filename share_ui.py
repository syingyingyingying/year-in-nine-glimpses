"""Choose a previously rendered version, verify nine images, share locally."""
import os
import sys
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import ImageTk
import share_export


class ShareDialog:
    def __init__(self,studio):
        self.studio=studio;self.project=studio.project
        choices=share_export.available(self.project)
        if not choices:
            messagebox.showinfo('没有成品','请先确认并导出九张海报。')
            return
        self.choices={f'{x["ratio"]}  ·  {x["version"]}':x for x in choices}
        current=getattr(studio,'last_output',None)
        initial=next((k for k,v in self.choices.items() if current is not None and self.project/v['path']==current),next(iter(self.choices)))
        self.win=tk.Toplevel(studio.root);self.win.title('分享九张图片 · 只复制成品')
        self.win.transient(studio.root);self.win.grab_set()
        body=ttk.Frame(self.win,padding=12);body.pack()
        left=ttk.Frame(body,padding=8);left.pack(side='left',anchor='n')
        right=ttk.Frame(body,padding=8);right.pack(side='left')
        self.choice=tk.StringVar(value=initial);self.fmt=tk.StringVar(value='PNG（无损）');self.zip=tk.BooleanVar(value=False)
        self.fmt_ids={'PNG（无损）':'png','JPG（体积更小）':'jpg'}
        ttk.Label(left,text='选择已导出版本').pack(anchor='w')
        ttk.Combobox(left,textvariable=self.choice,values=list(self.choices),state='readonly',width=28).pack(fill='x',pady=6)
        ttk.Combobox(left,textvariable=self.fmt,values=list(self.fmt_ids),state='readonly',width=28).pack(fill='x',pady=6)
        ttk.Checkbutton(left,text='另生成一个只含九图的 ZIP',variable=self.zip).pack(anchor='w',pady=6)
        ttk.Label(left,text='只保存 01–09 图片，不含原始照片、EXIF、项目说明或计划文件。不会发布。',wraplength=280).pack(anchor='w',pady=5)
        ttk.Button(left,text='核验并预览九图',command=self.preview,style='Accent.TButton').pack(fill='x',pady=6)
        self.confirm=ttk.Button(left,text='生成分享副本',command=self.apply,state='disabled');self.confirm.pack(fill='x',pady=5)
        self.info=ttk.Label(left,text='',wraplength=280);self.info.pack(anchor='w',pady=3)
        self.picture=ttk.Label(right,text='先核验已导出的成品',anchor='center');self.picture.pack()
        self.manifest=None;self.revision=0
        self.choice.trace_add('write',lambda *_:self.changed())
    def changed(self):
        self.revision+=1;self.manifest=None;self.confirm.configure(state='disabled')
        self.picture.configure(image='',text='请重新核验选择的导出版本')
    def preview(self):
        if self.studio.busy:return
        version=self.choices[self.choice.get()]['path'];self.changed();rev=self.revision
        self.studio.start('正在核验九张成品及元数据……',lambda:share_export.preview(self.project,version),
                          lambda result:self.result(result,rev))
    def result(self,result,rev):
        if not self.win.winfo_exists() or self.revision!=rev:return
        m,im=result;self.manifest=m;im.thumbnail((340,510));self.pic=ImageTk.PhotoImage(im);self.picture.configure(image=self.pic,text='')
        self.info.configure(text=f'{m["row"]["ratio"]} · 9张图均通过原有哈希、尺寸及元数据核验')
        self.confirm.configure(state='normal')
    def apply(self):
        if self.studio.busy or not self.manifest:return
        m=self.manifest;fmt=self.fmt_ids[self.fmt.get()];make_zip=self.zip.get();self.win.destroy()
        def done(out):
            self.studio.info.set(str(out/'images'))
            if sys.platform=='win32':os.startfile(out)
            else:messagebox.showinfo('分享副本已生成',str(out))
        self.studio.start('正在生成并核验独立分享文件……',lambda:share_export.export(self.project,m['row']['path'],fmt,make_zip,m['basis']),done)
