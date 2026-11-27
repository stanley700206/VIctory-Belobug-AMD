import os, sys, json, pathlib, subprocess, threading, queue, urllib.request, hashlib, zipfile, tempfile, shutil, datetime, re
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
P=pathlib.Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent
SET=P/'launcher_settings.json'; REPO='stanley700206/VIctory-Belobug-AMD'; Q=queue.Queue()
try: settings=json.loads(SET.read_text(encoding='utf-8'))
except Exception: settings={}
if sys.platform == 'win32':
 import ctypes
 ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Victory.Launcher')
root=tk.Tk(); root.title('Victory Launcher v1.0.1'); root.geometry('850x700'); root.minsize(720,600); root.configure(bg='#171a21')
# Load the bundled Windows icon, including in PyInstaller one-file mode.
icon_path=pathlib.Path(getattr(sys,'_MEIPASS',str(P)))/'logo.ico'
if sys.platform == 'win32' and icon_path.is_file():
 root.iconbitmap(default=str(icon_path))

style=ttk.Style(); style.theme_use('clam'); style.configure('.',background='#222630',foreground='#e8edf5',fieldbackground='#303642',font=('Microsoft JhengHei UI',10)); style.configure('TButton',padding=7); style.map('TButton',background=[('active','#405474')]); style.configure('TCombobox',fieldbackground='#303642',foreground='white'); style.map('TCombobox',fieldbackground=[('readonly','#303642')],foreground=[('readonly','white')]); style.configure('Title.TLabel',font=('Microsoft JhengHei UI',20,'bold'))
root.option_add('*TCombobox*Listbox.background','#303642'); root.option_add('*TCombobox*Listbox.foreground','white')
def var(k,d=''): return tk.StringVar(value=settings.get(k,d))
v=var('victory',str(P/'victory.exe' if (P/'victory.exe').exists() or not (P/'target/diag/victory.exe').exists() else P/'target/diag/victory.exe')); game=var('game'); gpu=var('gpu','自動'); model=var('model','series-x'); res=var('res','預設'); fps=tk.BooleanVar(value=settings.get('fps',False)); profile=tk.StringVar(); profiles=settings.get('profiles',{}); busy=False; proc=None; remote=None
f=ttk.Frame(root,padding=18); f.pack(fill='both',expand=True); f.columnconfigure(1,weight=1); f.rowconfigure(10,weight=1)
ttk.Label(f,text='VICTORY  /  Launcher',style='Title.TLabel').grid(row=0,column=0,columnspan=3,sticky='w',pady=(0,12))
def pick(x):
 p=filedialog.askopenfilename(filetypes=[('EXE','*.exe')]);
 if p: x.set(p)
for i,(label,x) in enumerate([('Victory 主程式',v),('遊戲執行檔',game)],1):
 ttk.Label(f,text=label).grid(row=i,column=0,sticky='w',pady=4); ttk.Entry(f,textvariable=x).grid(row=i,column=1,sticky='ew',padx=8); ttk.Button(f,text='瀏覽',command=lambda x=x:pick(x)).grid(row=i,column=2)
opts=ttk.Frame(f); opts.grid(row=3,column=0,columnspan=3,sticky='ew',pady=10)
for i,(label,x,values) in enumerate([('顯示卡',gpu,['自動','NVIDIA','AMD','Intel']),('主機模式',model,['series-x','series-s']),('解析度',res,['預設','1920x1080'])]):
 ttk.Label(opts,text=label).grid(row=0,column=i,sticky='w',padx=5); ttk.Combobox(opts,textvariable=x,values=values,state='readonly',width=18).grid(row=1,column=i,padx=5)
ttk.Checkbutton(f,text='實驗：目標 60 FPS（16.667 ms，不保證達成）',variable=fps).grid(row=4,column=0,columnspan=3,sticky='w')
def snapshot(): return dict(victory=v.get(),game=game.get(),gpu=gpu.get(),model=model.get(),res=res.get(),fps=fps.get())
def save():
 try: SET.write_text(json.dumps(dict(snapshot(),profiles=profiles),ensure_ascii=False,indent=2),encoding='utf-8')
 except OSError as e: log(str(e))
def load_profile():
 d=profiles.get(profile.get(),{}); 
 for k,x in [('victory',v),('game',game),('gpu',gpu),('model',model),('res',res),('fps',fps)]:
  if k in d:x.set(d[k])
def save_profile():
 n=simpledialog.askstring('遊戲設定','設定名稱：');
 if n: profiles[n]=snapshot(); combo['values']=list(profiles); profile.set(n); save()
def del_profile():
 if profile.get() in profiles and messagebox.askyesno('刪除','刪除此遊戲設定？'): profiles.pop(profile.get()); combo['values']=list(profiles); profile.set(''); save()
pf=ttk.Frame(f); pf.grid(row=5,column=0,columnspan=3,sticky='ew',pady=8); ttk.Label(pf,text='遊戲設定').pack(side='left'); combo=ttk.Combobox(pf,textvariable=profile,values=list(profiles),state='readonly'); combo.pack(side='left',padx=6); ttk.Button(pf,text='載入',command=load_profile).pack(side='left'); ttk.Button(pf,text='儲存',command=save_profile).pack(side='left'); ttk.Button(pf,text='刪除',command=del_profile).pack(side='left')
status=tk.StringVar(value='就緒'); buttons=[]
def log(s): Q.put(('log',str(s)))
def work(fn):
 global busy
 if busy:return
 busy=True; status.set('處理中…'); save()
 for b in buttons:b.state(['disabled'])
 def worker():
  try: fn()
  except Exception as e: log('錯誤：'+str(e))
  finally: Q.put(('done',None))
 threading.Thread(target=worker,daemon=True).start()
def run(kind):
 global proc
 exe=pathlib.Path(v.get()).resolve(); g=pathlib.Path(game.get()).resolve(); env=os.environ.copy()
 for k,val in {'VICTORY_D3D12_ADAPTER':{'自動':'','AMD':'Radeon'}.get(gpu.get(),gpu.get()),'VICTORY_OUTPUT':res.get() if model.get()=='series-x' and res.get()!='預設' else '', 'VICTORY_FRAME_INTERVAL_MS':'16.667' if fps.get() else ''}.items():
  if val:env[k]=val
  else:env.pop(k,None)
 if not exe.is_file():messagebox.showerror('錯誤','找不到 Victory 主程式');return
 if kind in ('run','inspect'):
  if not g.is_file() or g.suffix.lower()!='.exe' or g==exe:messagebox.showerror('錯誤','請選擇遊戲 EXE');return
  args=[['run','--console',model.get()]+(['--execute'] if kind=='run' else [])+[str(g)]]
 elif kind=='shader':
  if messagebox.askyesno('Shader','選擇資料夾？（否＝選擇檔案）'): s=filedialog.askdirectory()
  else:s=filedialog.askopenfilename()
  if not s:return
  args=[['shaders',s]]
 else:args=[['--version'],['config']]
 def task():
  global proc
  for a in args:
   log(subprocess.list2cmdline([str(exe)]+a)); proc=subprocess.Popen([str(exe)]+a,cwd=str(exe.parent.parent.parent if exe.parent.name=='diag' and exe.parent.parent.name=='target' else exe.parent),env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
   for line in iter(proc.stdout.readline,b''):log(line.decode('utf-8',errors='replace').rstrip())
   log('結束代碼：'+str(proc.wait()));proc=None
 work(task)
def fetch(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'VictoryLauncher/1.0','Accept':'application/vnd.github+json'}),timeout=60) as r:return r.read()
def check():
 def task():
  global remote
  remote=json.loads(fetch('https://api.github.com/repos/'+REPO+'/releases/latest')); log('最新發布：'+remote['tag_name']); log(remote.get('html_url','')); log('本機版本：'+str(settings.get('installed_tag','未知')))
 work(task)
def update():
 exe=pathlib.Path(v.get()).resolve()
 if exe.name.lower()!='victory.exe':messagebox.showerror('錯誤','更新目標必須是 victory.exe');return
 if not messagebox.askyesno('更新','從你的 GitHub Releases 下載最新版，驗證 SHA256 並備份原 EXE？'):return
 def task():
  r=json.loads(fetch('https://api.github.com/repos/'+REPO+'/releases/latest')); assets={a['name']:a['browser_download_url'] for a in r['assets']}; data=fetch(assets['Victory-Windows-x64.zip']); expected=fetch(assets['SHA256SUMS.txt']).decode().split()[0].lower()
  if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('SHA256 不符，取消更新')
  import io
  with zipfile.ZipFile(io.BytesIO(data)) as z: binary=z.read('target/diag/victory.exe')
  if binary[:2]!=b'MZ':raise ValueError('EXE 格式不符')
  exe.parent.mkdir(parents=True,exist_ok=True); backups=P/'backups';backups.mkdir(exist_ok=True)
  if exe.exists():shutil.copy2(exe,backups/('victory-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.exe'))
  tmp=exe.with_suffix('.update.tmp');tmp.write_bytes(binary)
  try:os.replace(tmp,exe)
  finally:tmp.unlink(missing_ok=True)
  Q.put(('tag',r['tag_name']));log('更新完成：'+r['tag_name'])
 work(task)
def restore():
 exe=pathlib.Path(v.get()).resolve(); b=filedialog.askopenfilename(initialdir=P/'backups',filetypes=[('EXE','*.exe')]);
 if not b or not messagebox.askyesno('還原','還原所選備份？目前版本也會備份。'):return
 def task():
  if exe.name.lower()!='victory.exe':raise ValueError('目標必須是 victory.exe')
  backups=P/'backups';backups.mkdir(exist_ok=True)
  if exe.exists():shutil.copy2(exe,backups/('victory-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.exe'))
  tmp=exe.with_suffix('.restore.tmp');shutil.copy2(b,tmp);os.replace(tmp,exe);Q.put(('tag','已還原，版本未知'));log('還原完成')
 work(task)
for row,items in [(6,[('啟動遊戲',lambda:run('run')),('Shader 預轉譯',lambda:run('shader')),('載入檢查',lambda:run('inspect')),('設定及版本',lambda:run('config'))]),(7,[('檢查更新',check),('下載並更新',update),('還原備份',restore),('開啟發布頁',lambda:__import__('webbrowser').open('https://github.com/'+REPO+'/releases/latest'))])]:
 bar=ttk.Frame(f);bar.grid(row=row,column=0,columnspan=3,sticky='ew',pady=4)
 for label,cmd in items:
  b=ttk.Button(bar,text=label,command=cmd);b.pack(side='left',padx=3);buttons.append(b)
ttk.Label(f,textvariable=status).grid(row=8,column=0,columnspan=3,sticky='w',pady=6)
ttk.Label(f,text='執行紀錄').grid(row=9,column=0,sticky='w'); out=tk.Text(f,bg='#10131a',fg='#b9e8ce',insertbackground='white',font=('Consolas',10),wrap='word');out.grid(row=10,column=0,columnspan=3,sticky='nsew');out.configure(state='disabled')
def poll():
 global busy
 try:
  while True:
   typ,val=Q.get_nowait()
   if typ=='log':
    out.configure(state='normal');out.insert('end',val+'\n');out.see('end');out.configure(state='disabled')
    try:
     (P/'logs').mkdir(exist_ok=True)
     with (P/'logs/launcher.log').open('a',encoding='utf-8') as l:l.write(val+'\n')
    except OSError:pass
   elif typ=='tag':settings['installed_tag']=val
   elif typ=='done':
    busy=False;status.set('就緒（請查看紀錄）');[b.state(['!disabled']) for b in buttons];save()
 except queue.Empty:pass
 root.after(100,poll)
def close():
 if busy:messagebox.showinfo('執行中','請等待目前工作結束後再關閉。');return
 save();root.destroy()
# Preserve update tag when saving settings.
oldsave=save
def save():
 try:SET.write_text(json.dumps(dict(snapshot(),profiles=profiles,installed_tag=settings.get('installed_tag','未知')),ensure_ascii=False,indent=2),encoding='utf-8')
 except OSError as e:log(str(e))
if len(sys.argv)>1 and pathlib.Path(sys.argv[1]).is_file():game.set(sys.argv[1])
root.protocol('WM_DELETE_WINDOW',close);root.after(100,poll);root.mainloop()
