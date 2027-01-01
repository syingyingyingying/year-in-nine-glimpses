"""A practical first-run path: inspect, add evidence, design, export, share."""
import tkinter as tk
from tkinter import ttk
import workbench


class WorkbenchDialog:
    def __init__(self,studio,status):
        self.studio=studio;self.status=status
        self.win=tk.Toplevel(studio.root);self.win.title('YING 制作向导 · 从相册到九张故事')
        self.win.transient(studio.root);self.win.grab_set()
        frame=ttk.Frame(self.win,padding=16);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='把这一年的故事塞进九张图片里。',style='Title.TLabel',wraplength=720).pack(anchor='w')
        ttk.Label(frame,text=f"已选 {status['selected']} / 导入 {status['imported']} 张 · 九页草稿",wraplength=720).pack(anchor='w',pady=(4,12))
        steps=[
            ('review','1  核对素材',f"{status['excluded']} 张排除；{status['duplicate_unused']} 张近重复未选；{status['unselected_groups']} 组未选；{status['import_errors']} 项导入失败",[
                ('照片审核',studio.open_reviewer)]),
            ('notes','2  补充真实回忆',f"{status['exact_date']} 张精确日期 · {status['month_only']} 张仅知月份 · {status['unknown_month']} 张未知；{status['with_notes']} 张有本人说明",[
                ('批量补备注',studio.open_batch_notes)]),
            ('story','3  发现和设计故事',f"{status['supported_lenses']} 种当前有据角度 · {status['story_pages']} 页已应用故事 · {status['styled_pages']} 页已选风格",[
                ('讲故事成册',studio.open_recap),('年度发现 / 选片 / 风格',studio.open_discoveries)]),
            ('export','4  核对成品',self.version_text(),[
                ('确认导出 9:16',studio.start_export),('排版体检',studio.open_visual_qa),('其他比例',studio.open_aspect)]),
            ('share','5  分享九张图','只复制 01–09 成品，不包含原照片与项目说明；不会发布。',[
                ('生成分享副本',studio.open_share),('打开成品目录',studio.open_output)])]
        for key,title,detail,buttons in steps:
            row=ttk.Frame(frame,padding=(2,6));row.pack(fill='x')
            text=ttk.Frame(row);text.pack(side='left',fill='x',expand=True)
            label=title+('  · 推荐下一步' if key==status['next_step'] else '')
            ttk.Label(text,text=label,font=('Microsoft YaHei UI',12,'bold')).pack(anchor='w')
            ttk.Label(text,text=detail,wraplength=420).pack(anchor='w',pady=(2,0))
            for label,fn in buttons:
                state='disabled' if key=='share' and not any(v['verified'] for v in status['versions']) else 'normal'
                if key=='export' and status['blockers'] and label!='排版体检':state='disabled'
                ttk.Button(row,text=label,command=lambda f=fn:self.launch(f),state=state).pack(side='right',padx=3)
            ttk.Separator(frame).pack(fill='x')
        if status['blockers']:
            ttk.Label(frame,text='当前需先修正：'+'；'.join(status['blockers']),wraplength=710,foreground='#a64935').pack(anchor='w',pady=6)
        ttk.Label(frame,text=status['caution'],wraplength=710,style='Small.TLabel').pack(anchor='w',pady=5)
        bottom=ttk.Frame(frame);bottom.pack(fill='x')
        ttk.Button(bottom,text='重新检查',command=lambda:self.launch(studio.open_workbench)).pack(side='left')
        ttk.Button(bottom,text='返回编辑',command=self.close,style='Accent.TButton').pack(side='right')
    def version_text(self):
        return ' / '.join(v['ratio']+'：'+workbench.STATUS_LABELS[v['status']]+(' ✓' if v['verified'] else '') for v in self.status['versions'])
    def close(self):
        if self.win.winfo_exists():self.win.destroy()
    def launch(self,fn):
        self.close();fn()
