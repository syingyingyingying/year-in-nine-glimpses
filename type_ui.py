"""Choose one text role, preview visual effects, then explicitly apply."""
import tkinter as tk
from tkinter import ttk,colorchooser,filedialog,messagebox
from PIL import ImageTk
import type_editor
import visual_styles
import typography


class TypeDialog:
    def __init__(self,studio):
        self.studio=studio;self.project=studio.project;self.index=studio.i;self.page=studio.pages[self.index]
        self.win=tk.Toplevel(studio.root);self.win.title('文字设计 · 分角色精修')
        self.win.transient(studio.root);self.win.grab_set()
        body=ttk.Frame(self.win,padding=12);body.pack(fill='both',expand=True)
        left=ttk.Frame(body,padding=8);left.pack(side='left',anchor='n')
        right=ttk.Frame(body,padding=8);right.pack(side='left')
        self.roles={typography.ROLES[k]:k for k in type_editor.available_roles(self.page)}
        self.fonts={v[0]:k for k,v in visual_styles.FONTS.items()}
        self.aligns={v:k for k,v in typography.ALIGNS.items()}
        self.role=tk.StringVar(value=next(iter(self.roles)))
        self.font=tk.StringVar();self.color=tk.StringVar();self.percent=tk.StringVar();self.align=tk.StringVar()
        self.manifest=None;self.file='';self.loading=False;self.revision=0
        def selector(label,var,values):
            ttk.Label(left,text=label).pack(anchor='w')
            field=ttk.Combobox(left,textvariable=var,values=list(values),state='readonly',width=29)
            field.pack(fill='x',pady=(3,8));return field
        combo=selector('文字角色',self.role,self.roles)
        combo.bind('<<ComboboxSelected>>',self.load_role)
        selector('字体',self.font,self.fonts)
        ttk.Button(left,text='本地 TTF / OTF / TTC',command=self.pick_font).pack(fill='x',pady=(0,8))
        ttk.Label(left,text='文字颜色（空白＝原版色）').pack(anchor='w')
        row=ttk.Frame(left);row.pack(fill='x',pady=4)
        ttk.Entry(row,textvariable=self.color,width=16).pack(side='left')
        ttk.Button(row,text='选色',command=self.pick_color).pack(side='left',padx=3)
        ttk.Button(row,text='原版',command=lambda:self.color.set('')).pack(side='left')
        selector('字号比例（自动适配安全区域）',self.percent,[str(i) for i in range(80,136,5)])
        selector('文字在原安全区内的位置',self.align,self.aligns)
        ttk.Label(left,text='每次保存一个角色，其他文字与照片保持原样。',wraplength=300).pack(anchor='w',pady=3)
        ttk.Button(left,text='预览当前设置',command=self.preview,style='Accent.TButton').pack(fill='x',pady=5)
        ttk.Button(left,text='预览恢复该角色默认',command=lambda:self.preview(reset=True)).pack(fill='x',pady=4)
        self.confirm=ttk.Button(left,text='确认应用',command=self.apply,state='disabled');self.confirm.pack(fill='x',pady=4)
        self.info=ttk.Label(left,text='',wraplength=310);self.info.pack(anchor='w',pady=5)
        self.picture=ttk.Label(right,text='先预览整张海报',anchor='center');self.picture.pack()
        for v in (self.font,self.color,self.percent,self.align):v.trace_add('write',lambda *_:self.changed())
        self.load_role()
    def changed(self):
        if self.loading:return
        self.revision+=1;self.manifest=None;self.confirm.configure(state='disabled')
    def load_role(self,*_):
        self.loading=True
        spec=self.page.get('text_styles',{}).get(self.roles[self.role.get()],{})
        self.font.set(visual_styles.FONTS[spec.get('font','default')][0])
        self.color.set(spec.get('color') or '')
        self.percent.set(str(spec.get('size_pct',100)))
        self.align.set(typography.ALIGNS[spec.get('align','left')])
        self.file=spec.get('font_file','')
        self.loading=False;self.changed()
        self.info.configure(text='选择角色并生成实际预览，原有标题字体（P10）仍可作为默认。')
    def pick_font(self):
        f=filedialog.askopenfilename(parent=self.win,filetypes=[('字体','*.ttf *.otf *.ttc')])
        if f:
            self.file=f;self.font.set(visual_styles.FONTS['custom'][0]);self.changed()
    def pick_color(self):
        try:result=colorchooser.askcolor(self.color.get() or '#333333',parent=self.win)
        except tk.TclError:result=colorchooser.askcolor('#333333',parent=self.win)
        if result[1]:self.color.set(result[1])
    def operation(self,reset=False):
        spec=dict(font=self.fonts[self.font.get()],color=self.color.get().strip() or None,
                  size_pct=int(self.percent.get()),align=self.aligns[self.align.get()])
        if spec['font']=='custom':spec['font_file']=self.file
        return dict(page=self.index+1,role=self.roles[self.role.get()],spec=None if reset else spec)
    def preview(self,reset=False):
        if self.studio.busy:return
        op=self.operation(reset)
        self.changed();revision=self.revision
        self.studio.start('正在渲染文字样式……',lambda:type_editor.preview(self.project,op),
                          lambda result:self.result(result,reset,revision))
    def result(self,result,reset,revision):
        if not self.win.winfo_exists() or revision!=self.revision:return
        m,im,_=result
        if self.operation(reset)!=m['operation']:return
        self.manifest=m;self.im=im;thumb=im.copy();thumb.thumbnail((330,540))
        self.pic=ImageTk.PhotoImage(thumb);self.picture.configure(image=self.pic,text='')
        rows=m['actual']
        if rows:
            families=' / '.join(dict.fromkeys(r['actual_font'] for r in rows))
            pt=[r['size'] for r in rows]
            detail=f'实际字体：{families}\n实际字号：{min(pt)}–{max(pt)} px'
        else:detail='已预览恢复当前主题默认角色样式'
        self.info.configure(text=detail+'\n'+'\n'.join(m['warnings']))
        self.confirm.configure(state='normal')
    def apply(self):
        if self.studio.busy or not self.manifest:return
        m=self.manifest;im=self.im
        if m['warnings'] and not messagebox.askyesno('检查预览','\n'.join(m['warnings'])+'\n仍确认应用？',parent=self.win):return
        self.win.destroy()
        self.studio.start('正在复核并保存文字样式……',lambda:type_editor.apply(self.project,m),
                          lambda pages:self.studio.quick_applied(pages,self.index,{self.index+1:im},[self.index+1]))
