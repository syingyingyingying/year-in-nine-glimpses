"""Select a rectangle on the privacy-processed full photo, then preview page."""
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import Image,ImageTk
import crop_editor
import layout_choices
import nine
import photo_crop


class CropDialog:
    def __init__(self,studio):
        self.studio=studio;self.project=studio.project;self.index=studio.i
        self.basis,rows,pages=layout_choices.snapshot(self.project)
        self.assets={a['id']:a for a in rows}
        self.win=tk.Toplevel(studio.root);self.win.title('自选裁剪 · 原图不修改')
        self.win.transient(studio.root);self.win.grab_set()
        body=ttk.Frame(self.win,padding=12);body.pack(fill='both',expand=True)
        left=ttk.Frame(body,padding=6);left.pack(side='left',anchor='n')
        right=ttk.Frame(body,padding=6);right.pack(side='left',anchor='n')
        self.names={s['id']+'  '+self.assets[s['id']]['file']:s['id'] for s in pages[self.index]['slots']}
        self.photo=tk.StringVar(value=next(iter(self.names)))
        ttk.Label(left,text='在完整照片上拖出保留区域').pack(anchor='w')
        self.combo=ttk.Combobox(left,textvariable=self.photo,values=list(self.names),state='readonly',width=44)
        self.combo.pack(fill='x',pady=6)
        self.canvas=tk.Canvas(left,bg='#e1e1df',highlightthickness=0,width=500,height=340)
        self.canvas.pack()
        self.status=tk.StringVar();ttk.Label(left,textvariable=self.status,wraplength=500).pack(anchor='w',pady=6)
        self.preview_label=ttk.Label(right,text='预览整张海报后再应用',anchor='center')
        self.preview_label.pack()
        bar=ttk.Frame(left);bar.pack(fill='x',pady=5)
        ttk.Button(bar,text='恢复整图',command=self.reset).pack(side='left')
        self.preview_button=ttk.Button(bar,text='预览本页效果',command=self.preview,style='Accent.TButton');self.preview_button.pack(side='left',padx=6)
        self.confirm=ttk.Button(bar,text='确认应用',command=self.apply,state='disabled');self.confirm.pack(side='right')
        ttk.Label(left,text='先检查人物、重要细节及裁剪边界。裁剪只保存坐标，可恢复；其它八页不变。',wraplength=490).pack(anchor='w')
        self.combo.bind('<<ComboboxSelected>>',self.load)
        self.canvas.bind('<ButtonPress-1>',self.down)
        self.canvas.bind('<B1-Motion>',self.motion)
        self.canvas.bind('<ButtonRelease-1>',self.up)
        self.manifest=None;self.start_point=None
        self.load()

    def key(self):return self.names[self.photo.get()]
    def invalidate(self):
        self.manifest=None;self.confirm.configure(state='disabled')
        self.preview_label.configure(image='',text='请预览本页效果')
    def load(self,*_):
        self.invalidate()
        self.start_point=None
        a=self.assets[self.key()]
        source=self.project/'images'/(a['id']+'.png')
        try:
            if nine.digest(source.read_bytes())!=a['hash']:raise ValueError('原图已变化')
            with Image.open(source) as img:
                im=nine.protect(img.convert('RGB'),a['redact'])
            if im.size!=(a['width'],a['height']):raise ValueError('原图尺寸与素材记录不符')
            box=photo_crop.validate(a,a.get('crop_box'))
        except (OSError,ValueError) as error:
            self.canvas.delete('all');self.source_size=None
            self.status.set(str(error));self.preview_button.configure(state='disabled')
            return
        self.preview_button.configure(state='normal')
        self.source_size=im.size
        im.thumbnail((500,340),Image.Resampling.LANCZOS);self.display_size=im.size
        self.canvas.configure(width=im.width,height=im.height);self.canvas.delete('all')
        self.full=ImageTk.PhotoImage(im);self.canvas.create_image(0,0,anchor='nw',image=self.full)
        self.box=box
        self.draw()

    def draw(self):
        self.canvas.delete('selection');w,h=self.source_size;dw,dh=self.display_size
        if self.box:
            x,y,r,b=self.box
            l,t,x2,y2=x*dw/w,y*dh/h,r*dw/w,b*dh/h
            for rect in [(0,0,dw,t),(0,y2,dw,dh),(0,t,l,y2),(x2,t,dw,y2)]:
                self.canvas.create_rectangle(*rect,fill='#172626',stipple='gray50',outline='',tags='selection')
            self.canvas.create_rectangle(l,t,x2,y2,outline='#ffdf61',width=3,tags='selection')
            self.status.set(f'保留 {r-x} × {b-y} 像素 · 原图 {w} × {h} · {(r-x)*(b-y)/(w*h):.0%} 面积')
        else:self.status.set(f'完整照片 · {w} × {h} 像素')
    def reset(self):
        if self.source_size is None:return
        self.start_point=None;self.box=None;self.invalidate();self.draw()
    def down(self,event):
        if self.studio.busy or self.source_size is None:return
        self.start_point=(event.x,event.y);self.invalidate()
    def motion(self,event):
        if self.start_point is None:return
        self.canvas.delete('drag')
        self.canvas.create_rectangle(*self.start_point,event.x,event.y,outline='#ffdf61',width=2,tags='drag')
    def up(self,event):
        if self.start_point is None:return
        start=self.start_point;self.start_point=None
        self.canvas.delete('drag')
        try:
            b=photo_crop.drag_to_box(start,(event.x,event.y),self.display_size,self.source_size)
            self.box=photo_crop.validate(self.assets[self.key()],b)
        except ValueError as e:messagebox.showinfo('调整选区',str(e),parent=self.win)
        self.draw()
    def operation(self):return dict(page=self.index+1,photo=self.key(),box=self.box)
    def preview(self):
        if self.studio.busy or self.source_size is None:return
        if layout_choices.snapshot(self.project)[0]!=self.basis:
            return messagebox.showerror('草稿已变化','请关闭后重新打开裁剪工具。',parent=self.win)
        op=self.operation()
        self.studio.start('正在重新排版并验证裁剪……',lambda:crop_editor.preview(self.project,op),self.result)
    def result(self,result):
        if not self.win.winfo_exists():return
        m,im,_,_=result
        if m['operation']!=self.operation():return
        self.manifest=m;self.preview_image=im
        small=im.copy();small.thumbnail((320,510))
        self.pic=ImageTk.PhotoImage(small);self.preview_label.configure(image=self.pic,text='')
        self.status.set(self.status.get()+f'\n整页照片占比 {m["coverage"]:.0%}；确认后才保存。')
        self.confirm.configure(state='normal')
    def apply(self):
        if not self.manifest or self.studio.busy:return
        m=self.manifest;im=self.preview_image
        self.win.destroy()
        def done(result):
            pages,assets=result
            self.studio.assets={a['id']:a for a in assets}
            self.studio.quick_applied(pages,self.index,{self.index+1:im},[self.index+1])
        self.studio.start('正在确认并保存裁剪坐标……',lambda:crop_editor.apply(self.project,m),done)
