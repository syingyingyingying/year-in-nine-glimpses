"""Check YING's basic local setup without installing or transmitting anything."""
import argparse
import importlib.util
import json
import sys


def run():
    result={'python':{'version':sys.version.split()[0],'ok':sys.version_info>=(3,11)}}
    try:
        import PIL
        import font_config
        result['pillow']=dict(version=PIL.__version__,ok=int(PIL.__version__.split('.')[0])>=11)
        result['fonts']=font_config.probe()
    except ImportError:
        result['pillow']=dict(ok=False,error='请先在虚拟环境运行 python -m pip install Pillow')
        result['fonts']={}
    try:
        import tkinter as tk
        try:
            root=tk.Tk();root.withdraw();root.destroy()
            result['desktop']=dict(ok=True,detail='Tkinter display available')
        except tk.TclError as e:
            result['desktop']=dict(ok=False,detail='无可用窗口显示；仍可使用 CLI。',error=str(e))
    except ImportError:
        result['desktop']=dict(ok=False,detail='Tkinter 未安装；仍可使用 CLI。')
    result['optional']={'heic':importlib.util.find_spec('pillow_heif') is not None,
                        'offline_ai_runtime':importlib.util.find_spec('onnxruntime') is not None}
    result['cli_ready']=result['python']['ok'] and result['pillow']['ok'] and all(
        result['fonts'].get(r,{}).get('ok',False) for r in ('regular','bold'))
    result['desktop_ready']=result['cli_ready'] and result['desktop']['ok']
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--json',action='store_true');args=p.parse_args()
    r=run()
    if args.json:print(json.dumps(r,ensure_ascii=False,indent=2))
    else:
        for role in ('python','pillow','regular','bold','desktop'):
            v=r['fonts'].get(role,{}) if role in ('regular','bold') else r.get(role,{})
            print(('OK' if v.get('ok') else '检查')+'  '+role+'  '+str(v.get('family') or v.get('version') or v.get('detail') or v.get('error') or ''))
        print('CLI:', '可用' if r['cli_ready'] else '请先完成上述检查')
        print('Studio:', '显示环境可用，交互仍需实测' if r['desktop_ready'] else '当前不可用；CLI 不依赖桌面')
        print('可选：HEIC',r['optional']['heic'],'| 离线识图运行时',r['optional']['offline_ai_runtime'])
    return 0 if r['cli_ready'] else 1


if __name__=='__main__':sys.exit(main())
