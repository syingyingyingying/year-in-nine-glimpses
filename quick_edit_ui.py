"""Small local dialog for photo-level editing. Rendering uses Studio's worker."""
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from PIL import Image,ImageTk
import nine
import photo_edit
import layout_choices


ACTIONS={'换成素材池照片':'replace','添加素材池照片':'add','移出本页':'remove',
         '移至其它页':'move','交换两张照片':'swap','修改照片说明':'caption'}


class QuickEdit:
    def __init__(self,studio):
        self.studio=studio;self.project=studio.project;self.index=studio.i
        self.basis,rows,pages=layout_choices.snapshot(self.project)
        self.assets={a['id']:a for a in rows};self.pages=pages;self.used=photo_edit.assignments(pages)
        self.win=tk.Toplevel(studio.root);self.win.title('本页照片精修');self.win.transient(studio.root);self.win.grab_set()
        box=ttk.Frame(self.win,padding=18);box.pack(fill='both',expand=True)
        ttk.Label(box,text='选择照片与操作 · 预览后才保存',font=('Microsoft YaHei UI',14,'bold')).pack(anchor='w')
        self.action=tk.StringVar(value=next(iter(ACTIONS)));self.photo=tk.StringVar();self.other=tk.StringVar();self.target=tk.StringVar(value='1');self.caption=tk.StringVar()
        ttk.Combobox(box,textvariable=self.action,values=list(ACTIONS),state='readonly',width=28).pack(anchor='w',pady=8)
        cols=ttk.Frame(box);cols.pack(fill='x')
        left=ttk.Frame(cols,padding=5);right=ttk.Frame(cols,padding=5);left.pack(side='left');right.pack(side='left')
        self.first=ttk.Combobox(left,textvariable=self.photo,state='readonly',width=40);self.first.pack()
        self.second=ttk.Combobox(right,textvariable=self.other,state='readonly',width=40);self.second.pack()
        self.img_a=ttk.Label(left,text='当前照片');self.img_a.pack(pady=5)
        self.img_b=ttk.Label(right,text='候选照片');self.img_b.pack(pady=5)
        self.target_row=ttk.Frame(box);self.target_row.pack(anchor='w')
        ttk.Label(self.target_row,text='目标页').pack(side='left')
        ttk.Combobox(self.target_row,textvariable=self.target,values=[str(i) for i in range(1,10)],state='readonly',width=6).pack(side='left',padx=6)
        self.caption_row=ttk.Frame(box);self.caption_row.pack(fill='x')
        ttk.Label(self.caption_row,text='新说明').pack(side='left')
        ttk.Entry(self.caption_row,textvariable=self.caption,width=60).pack(side='left',padx=5)
        self.info=ttk.Label(box,text='',wraplength=700);self.info.pack(anchor='w',pady=6)
        bar=ttk.Frame(box);bar.pack(fill='x',pady=8)
        ttk.Button(bar,text='预览调整',command=self.preview,style='Accent.TButton').pack(side='left')
        ttk.Button(bar,text='导入新照片到素材池',command=self.import_files).pack(side='left',padx=5)
        ttk.Button(bar,text='取消',command=self.win.destroy).pack(side='right')
        self.action.trace_add('write',lambda *_:self.refresh())
        self.first.bind('<<ComboboxSelected>>',lambda _:self.show_photos())
        self.second.bind('<<ComboboxSelected>>',lambda _:self.show_photos())
        self.refresh()

    def label(self,id):
        a=self.assets[id]
        location=f'第{self.used[id][0]+1}页' if id in self.used else '素材池'
        return f"{id}  {location}  {a['file']}"
    def id(self,var):return var.get().split('  ',1)[0]
    def refresh(self):
        mode=ACTIONS[self.action.get()]
        current=[s['id'] for s in self.pages[self.index]['slots']]
        unused=[a for a in self.assets if a not in self.used and not self.assets[a]['exclude']]
        primary=unused if mode=='add' else current
        secondary=unused if mode=='replace' else list(self.used) if mode=='swap' else []
        self.first['values']=[self.label(i) for i in primary]
        self.second['values']=[self.label(i) for i in secondary]
        self.photo.set(self.label(primary[0]) if primary else '')
        self.other.set(self.label(secondary[0]) if secondary else '')
        self.second.configure(state='readonly' if secondary else 'disabled')
        self.target_row.pack_forget();self.caption_row.pack_forget()
        if mode=='move':self.target_row.pack(before=self.info,anchor='w');self.target.set(str(1 if self.index!=0 else 2))
        if mode=='caption':self.caption_row.pack(before=self.info,fill='x')
        self.info.configure(text=f'素材池有 {len(unused)} 张未编入海报的照片。移除只退回素材池，不删除原文件。\n锁页、重复检查及时间线顺序会在预览时验证。')
        self.show_photos()
    def show_photos(self):
        for variable,widget in [(self.photo,self.img_a),(self.other,self.img_b)]:
            id=self.id(variable)
            if id not in self.assets:widget.configure(image='',text='无');continue
            try:
                im=review_photo(self.project,self.assets[id]);im.thumbnail((300,200))
                pic=ImageTk.PhotoImage(im);widget.image=pic;widget.configure(image=pic,text='')
            except Exception:widget.configure(image='',text='无法读取')
        if ACTIONS[self.action.get()]=='caption':
            id=self.id(self.photo)
            slot=next((s for s in self.pages[self.index]['slots'] if s['id']==id),None)
            self.caption.set(slot['caption'] if slot else '')
    def import_files(self):
        if self.studio.busy:return
        files=filedialog.askopenfilenames(parent=self.win,title='追加照片到素材池',
            filetypes=[('图片','*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff *.heic *.heif'),('所有文件','*')])
        if not files:return
        self.win.destroy()
        def done(result):
            self.studio.load(self.project,nine.read(self.project/'board_plan.json'))
            self.studio.refresh(self.index)
            messagebox.showinfo('追加照片',f"已加入 {len(result['added'])} 张，跳过 {len(result['skipped'])} 张。原有九页未改变。")
            QuickEdit(self.studio)
        self.studio.start('正在追加本地照片到素材池……',lambda:photo_edit.import_photos(self.project,files),done)
    def preview(self):
        if self.studio.busy:return
        if layout_choices.snapshot(self.project)[0]!=self.basis:
            return messagebox.showerror('草稿已变化','请关闭并重新打开精修。',parent=self.win)
        mode=ACTIONS[self.action.get()];op={'action':mode,'photo':self.id(self.photo)}
        if mode in ('replace','swap'):op['other']=self.id(self.other)
        if mode=='move':op['page']=int(self.target.get())
        if mode=='add':op['page']=self.index+1
        if mode=='caption':op['caption']=self.caption.get()
        self.studio.start('正在生成照片调整预览……',lambda:photo_edit.preview(self.project,op),self.result)
    def result(self,result):
        if not self.win.winfo_exists():return
        manifest,images,_=result
        dlg=tk.Toplevel(self.win);dlg.title('查看精修后的页面');dlg.transient(self.win);dlg.grab_set()
        row=ttk.Frame(dlg,padding=12);row.pack()
        dlg.images=[]
        for i,im in images.items():
            card=ttk.Frame(row,padding=5);card.pack(side='left')
            img=im.copy();img.thumbnail((300,530));pic=ImageTk.PhotoImage(img);dlg.images.append(pic)
            ttk.Label(card,text=f'第 {i} 页 · {manifest["stats"][str(i)]["photos"]} 张').pack()
            ttk.Label(card,image=pic).pack()
        ttk.Label(dlg,text='保留其它页及标题；请核对新照片与现有文案是否相符。').pack()
        def back():
            dlg.destroy();self.win.grab_set()
        def choose():
            dlg.destroy();self.win.destroy()
            self.studio.start('正在验证并保存局部精修……',lambda:photo_edit.apply(self.project,manifest),
                lambda pages:self.studio.quick_applied(pages,self.index,images,manifest['affected']))
        bar=ttk.Frame(dlg,padding=10);bar.pack(fill='x')
        ttk.Button(bar,text='返回修改',command=back).pack(side='left')
        ttk.Button(bar,text='确认应用',style='Accent.TButton',command=choose).pack(side='right')
        dlg.protocol('WM_DELETE_WINDOW',back)


def review_photo(project,a):
    # Only display the same privacy-processed photo that the poster uses.
    from review import load_photo
    import photo_crop
    return photo_crop.extract(load_photo(project,a),a)
