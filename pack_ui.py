"""Side-by-side real previews; choose only after checking the current page."""
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import ImageTk
import pack_editor


def show(studio,project,index,result):
    manifest,images=result
    if studio.project!=project or studio.i!=index:return
    win=tk.Toplevel(studio.root);win.title('组合风格 · 同一页真实效果')
    win.transient(studio.root);win.grab_set()
    body=ttk.Frame(win,padding=10);body.pack()
    ttk.Label(body,text='不换图、不改文案，保留已有单张相框及独立文字设置。').pack(anchor='w')
    holder=ttk.Frame(body);holder.pack(fill='both',expand=True)
    canvas=tk.Canvas(holder,width=765,height=510,highlightthickness=0)
    scrollbar=ttk.Scrollbar(holder,orient='vertical',command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set);canvas.pack(side='left',fill='both',expand=True);scrollbar.pack(side='right',fill='y')
    grid=ttk.Frame(canvas);canvas.create_window((0,0),window=grid,anchor='nw')
    grid.bind('<Configure>',lambda _:canvas.configure(scrollregion=canvas.bbox('all')))
    win.pics=[]
    def choose(mode):
        warnings=manifest['choices'][mode]['warnings']
        if warnings and not messagebox.askyesno('检查效果','\n'.join(warnings)+'\n仍应用？',parent=win):return
        im=images[mode];win.destroy()
        studio.start('正在核对并应用风格……',lambda:pack_editor.apply(project,manifest,mode),
                     lambda pages:studio.quick_applied(pages,index,{index+1:im},[index+1]))
    for i,(mode,im) in enumerate(images.items()):
        card=ttk.Frame(grid,padding=5);card.grid(row=i//4,column=i%4,sticky='n')
        thumb=im.copy();thumb.thumbnail((175,255));pic=ImageTk.PhotoImage(thumb);win.pics.append(pic)
        ttk.Label(card,image=pic).pack()
        rec=manifest['choices'][mode]
        ttk.Label(card,text=rec['label'],font=('Microsoft YaHei UI',11,'bold')).pack(pady=3)
        ttk.Label(card,text=f"照片占比 {rec['coverage']:.0%}").pack()
        if rec['warnings']:ttk.Label(card,text='；'.join(rec['warnings']),wraplength=160).pack()
        ttk.Button(card,text='保留当前' if mode=='current' else '使用此版',command=lambda mode=mode:choose(mode)).pack(pady=4)
    if manifest['unavailable']:
        ttk.Label(body,text='不适用：'+'；'.join(pack_editor.LABELS[k]+'：'+v for k,v in manifest['unavailable'].items()),wraplength=720).pack(anchor='w')
    ttk.Button(body,text='取消',command=win.destroy).pack(anchor='e',pady=5)
