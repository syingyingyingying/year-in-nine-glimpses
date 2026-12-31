"""Local frame/font picker with an actual rendered preview."""
import tkinter as tk
from tkinter import ttk,filedialog
from PIL import ImageTk
import style_editor
import visual_styles


class StyleDialog:
    def __init__(self,studio):
        self.studio=studio;self.project=studio.project;self.index=studio.i
        self.page=studio.pages[self.index]
        self.win=tk.Toplevel(studio.root);self.win.title('照片相框与标题字体');self.win.transient(studio.root);self.win.grab_set()
        body=ttk.Frame(self.win,padding=14);body.pack()
        left=ttk.Frame(body,padding=10);left.pack(side='left',anchor='n')
        right=ttk.Frame(body,padding=10);right.pack(side='left')
        self.scope=tk.StringVar(value='本页全部照片');self.frame=tk.StringVar(value='保持不变');self.font=tk.StringVar(value='保持不变')
        self.scope_ids={'本页全部照片':None}
        self.scope_ids.update({s['id']+'  '+studio.assets[s['id']]['file']:s['id'] for s in self.page['slots']})
        ttk.Label(left,text='相框应用范围').pack(anchor='w')
        ttk.Combobox(left,textvariable=self.scope,values=list(self.scope_ids),state='readonly',width=31).pack(pady=(3,10))
        self.frame_ids={'保持不变':None,'沿用本页相框':'inherit'}
        self.frame_ids.update({v:k for k,v in visual_styles.FRAMES.items()})
        ttk.Label(left,text='照片相框').pack(anchor='w')
        self.frame_combo=ttk.Combobox(left,textvariable=self.frame,values=['保持不变',*visual_styles.FRAMES.values()],state='readonly',width=31)
        self.frame_combo.pack(pady=(3,10))
        self.font_ids={'保持不变':None};self.font_ids.update({v[0]:k for k,v in visual_styles.FONTS.items()})
        ttk.Label(left,text='本页标题字体').pack(anchor='w')
        ttk.Combobox(left,textvariable=self.font,values=list(self.font_ids),state='readonly',width=31).pack(pady=(3,10))
        ttk.Button(left,text='选择本地字体文件',command=self.choose_font).pack(fill='x',pady=3)
        self.info=ttk.Label(left,text='字体使用本机字体，缺失时回退；预览后可查看实际字体。',wraplength=280)
        self.info.pack(anchor='w',pady=6)
        ttk.Button(left,text='生成真实预览',command=self.preview,style='Accent.TButton').pack(fill='x',pady=7)
        self.confirm=ttk.Button(left,text='确认应用',command=self.apply,state='disabled');self.confirm.pack(fill='x')
        ttk.Button(left,text='取消',command=self.win.destroy).pack(fill='x',pady=7)
        self.picture=ttk.Label(right,text='先选择风格再生成预览',anchor='center');self.picture.pack()
        self.custom_file=self.page.get('title_font_file','')
        self.manifest=None
        for var in (self.scope,self.frame,self.font):var.trace_add('write',lambda *_:self.changed())
    def changed(self):
        options=['保持不变',*visual_styles.FRAMES.values()]
        if self.scope_ids[self.scope.get()] is not None:options.insert(1,'沿用本页相框')
        self.frame_combo['values']=options
        if self.frame.get() not in options:self.frame.set('保持不变')
        self.manifest=None;self.confirm.configure(state='disabled')
    def choose_font(self):
        file=filedialog.askopenfilename(parent=self.win,title='选择本地字体',
            filetypes=[('字体','*.ttf *.otf *.ttc')])
        if file:
            self.custom_file=file;self.font.set(visual_styles.FONTS['custom'][0]);self.changed()
    def operation(self):
        op=dict(page=self.index+1,photo=self.scope_ids[self.scope.get()],
                frame=self.frame_ids[self.frame.get()],font=self.font_ids[self.font.get()])
        if op['font']=='custom':op['font_file']=self.custom_file
        return op
    def preview(self):
        if self.studio.busy:return
        op=self.operation()
        self.studio.start('正在渲染相框和字体……',lambda:style_editor.preview(self.project,op),self.result)
    def result(self,result):
        if not self.win.winfo_exists():return
        manifest,im,_=result
        if self.operation()!=manifest['operation']:return
        self.manifest=manifest;self.image=im;small=im.copy();small.thumbnail((320,530))
        self.pic=ImageTk.PhotoImage(small);self.picture.configure(image=self.pic,text='')
        actual=manifest['actual_font'] or '原有字体设置'
        self.info.configure(text=f"照片占比 {manifest['coverage']:.0%}\n实际标题字体：{actual}")
        self.confirm.configure(state='normal')
    def apply(self):
        if self.studio.busy or self.manifest is None:return
        manifest=self.manifest;im=self.image;self.win.destroy()
        self.studio.start('正在验证并保存风格……',lambda:style_editor.apply(self.project,manifest),
          lambda pages:self.studio.quick_applied(pages,self.index,{self.index+1:im},[self.index+1]))
