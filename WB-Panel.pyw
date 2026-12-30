import tkinter as tk
from tkinter import messagebox
import os,sys,json,tempfile
from pathlib import Path
file=Path(__file__).with_name('.wb-choice.json')
options=[('auto','按任务自动选择','根据初筛、研究、推导和复核分别选模'),('buaa','BUAA · DeepSeek','北航'),('hy4.1-flash','Hy4.1 Flash','初筛'),('kimi-k3.2-flash','Kimi K3.2 Flash','研究与写作'),('deepseek-v4.1-flash','WB · DeepSeek V4.1 Flash','数理推导'),('minimax-m4','MiniMax M4','复杂复核'),('qwen4-max','Qwen4 Max',''),('hy4std','Hy4',''),('minimax-m4-highspeed','MiniMax M4 Highspeed','')]
names=dict((k,n) for k,n,_ in options)
import time,re
def snapshot():
 best=0
 result={}
 for f in (Path.home()/'.workbuddy/storage').glob('user-*-personal/scoped/*/wb-product-config.json'):
  try:
   j=json.loads(f.read_text(encoding='utf-8-sig'))['product-config-snapshot']
   stamp=int(j['savedAt'])/1000
   if stamp<=best or stamp>time.time()+300:continue
   data={}
   for m in j['data']['models']:
    val=str(m.get('credits',''))
    if m.get('id') in names and re.fullmatch(r'x[0-9]+(?:[.][0-9]+)?',val):
     data[m['id']]=format(float(val[1:]),'.2f')+'×'
   result,best=data,stamp
  except (ValueError,KeyError,OSError,TypeError,AttributeError):continue
 return {'auto':'随任务',**{k:('校内额度' if k=='buaa' else result.get(k,'待更新')) for k in names if k!='auto'}},best
rates,stamp={},0
offers={}
import ctypes
from ctypes import wintypes
test='--test' in sys.argv
if test:
 tmp=tempfile.TemporaryDirectory()
 file=Path(tmp.name)/'selection.json'
cache=file.with_name('.wb-rates-daily.json')
mode=file.with_name('.wb-lead.json')
def atomic(dest,obj):
 with tempfile.NamedTemporaryFile('w',dir=str(dest.parent),delete=False) as f:json.dump(obj,f)
 os.replace(f.name,str(dest))
def daily():
 day=time.strftime('%Y-%m-%d')
 try:
  data=json.loads(cache.read_text())
  if data['day']==day and set(data['rates'])==set(names):return data['rates'],data['stamp']
 except (OSError,ValueError,KeyError,TypeError):pass
 values,ts=snapshot()
 try:atomic(cache,dict(day=day,rates=values,stamp=ts))
 except OSError:pass
 return values,ts
def enabled():
 try:return json.loads(mode.read_text()).get('enabled') is True
 except Exception:return False
rates,stamp=daily()
u=ctypes.windll.user32
standalone=False
if not test and not standalone:
 kernel=ctypes.WinDLL('kernel32',use_last_error=True)
 kernel.CreateMutexW.restype=wintypes.HANDLE
 lock=kernel.CreateMutexW(None,False,'Local\\WBPanel_Augustus_v8')
 if ctypes.get_last_error()==183:
  file.with_name('.wb-show').touch()
  sys.exit()
try:u.SetProcessDpiAwarenessContext(-4)
except Exception:pass
root=tk.Tk()
root.withdraw()
root.title('WB · 子代理')
root.overrideredirect(True)
root.attributes('-topmost',True)
root.configure(bg='#e3e5e8')
posfile=file.with_name('.wb-dock.json')
showfile=file.with_name('.wb-show')
expanded=False
def read():
 try:return json.loads(file.read_text(encoding='utf-8-sig'))['model']
 except FileNotFoundError:return 'auto'
 except Exception:return ''
def label(parent,text,color,bg,size=10,bold=False,**kw):
 return tk.Label(parent,text=text,fg=color,bg=bg,font=('Microsoft YaHei UI',size,'bold' if bold else 'normal'),bd=0,**kw)
navy='#f4f5f7'
white='#ffffff'
teal='#006d63'
bar=tk.Frame(root,bg=navy)
bar.pack(fill='x',padx=1,pady=1)
grab=label(bar,'WB','#147264',navy,10,True,cursor='fleur',padx=9,pady=4)
grab.pack(side='left')
close=label(bar,'×','#676b73',navy,13,cursor='hand2',padx=8)
close.pack(side='right',fill='y')
close.bind('<Button-1>',lambda e:root.destroy())
arrow=label(bar,'▾',"#30343a",navy,11,cursor='hand2',padx=4)
arrow.pack(side='right')
title=label(bar,'',"#30343a",navy,10,True,cursor='hand2',anchor='w',padx=4)
title.pack(side='left',fill='both',expand=True)
body=tk.Frame(root,bg=white)
def mark_override():
 if (file.parent/'parent.txt').exists():(file.parent/'override').touch()
def lead_toggle():
 try:atomic(mode,dict(enabled=not enabled()));mark_override()
 except OSError as e:messagebox.showerror('无法保存',str(e),parent=root);return
 refresh()
 position()
quick=tk.Button(bar,command=lead_toggle,font=('Microsoft YaHei UI',10,'bold'),bd=0,relief='flat',cursor='hand2',padx=7)
quick.pack(side='left',before=title,padx=(0,6),pady=3)
lead=tk.Button(body,command=lead_toggle,font=('Microsoft YaHei UI',10,'bold'),relief='flat',cursor='hand2',pady=6)
lead.pack(fill='x',padx=10,pady=(10,2))
label(body,'委托交给所选渠道，BUAA 使用北航接口。', '#526574',white,9,anchor='w',padx=10,pady=4).pack(fill='x')
label(body,'选择子代理模型' ,'#465e6e',white,9,True,anchor='w',padx=14,pady=10).pack(fill='x')
reviewfile=file.with_name('.wb-review.json')
def reviewer():
 try:return json.loads(reviewfile.read_text())['review']
 except Exception:return 'off'
def selectreview(k):
 try:atomic(reviewfile,dict(review=k));mark_override()
 except OSError as e:messagebox.showerror('保存失败',str(e),parent=root);return
 refresh()
reviewbox=tk.Frame(body,bg=white)
reviewbox.pack(fill='x',before=lead,padx=10,pady=6)
label(reviewbox,'回答审查','#263747',white,10,True).pack(anchor='w')
buttons={}
for k,n in [('off','不审查'),('buaa','BUAA 审查'),('gpt','GPT 审查')]:
 btn=tk.Button(reviewbox,text=n,command=lambda k=k:selectreview(k),relief='flat',font=('Microsoft YaHei UI',10),cursor='hand2',pady=5)
 btn.pack(side='left',expand=True,fill='x',padx=2)
 buttons[k]=btn
hint=label(body,'','#475d72',white,9,anchor='w',padx=10)
hint.pack(before=lead,fill='x')
campus=tk.Button(body,text='选择 BUAA 子代理 · 北航 DeepSeek',command=lambda:choose('buaa'),font=('Microsoft YaHei UI',11,'bold'),relief='flat',cursor='hand2',pady=7)
campus.pack(before=reviewbox,fill='x',padx=10,pady=(8,2))
rows={}
def refresh():
 k=read()
 campus.config(text='已选 BUAA 子代理 · 北航 DeepSeek' if k=='buaa' else '选择 BUAA 子代理 · 北航 DeepSeek',bg=teal if k=='buaa' else '#d9f3ed',fg='white' if k=='buaa' else teal)
 on=enabled()
 rv=reviewer()
 for review_id,btn in buttons.items():btn.config(bg=teal if rv==review_id else '#edf1f4',fg=white if rv==review_id else navy)
 hint.config(text={'off':'直接交付子代理结果','buaa':'任务和回答将发送至北航 DeepSeek 复核','gpt':'由当前 GPT 主会话复核，需使用 GPT 主模型'}.get(rv,'请选择审查方式'))
 lead.config(text='子代理主办   ·   已开启' if on else '子代理主办   ·   已关闭',bg=teal if on else '#edf1f4',fg=white if on else navy)
 grab.config(text='⠿')
 quick.config(text='子代理 · 开' if on else '子代理 · 关',bg=teal if on else '#e3e9ed',fg=white if on else '#25394a')
 title.config(text=('自动选择' if k=='auto' else names.get(k,'请重新选择'))+'  ·  '+{'off':'不审查','buaa':'BUAA 审查','gpt':'GPT 审查'}.get(rv,'待设置'))
 for ident,(row,mark,txt,tag,price) in rows.items():
  bg='#e1f6f0' if k==ident else white
  for w in (row,mark,txt,tag,price):w.config(bg=bg)
  mark.config(text='✓' if k==ident else '')
base=file.parent
sessions=base/'.wb-sessions'
selected=''
seen=None
pinned=False
def active_chat():
 try:return (sessions/'active.txt').read_text().strip()
 except OSError:return ''
def switch_chat(key,manual=True):
 global selected,file,mode,reviewfile,pinned
 d=base
 name='新会话默认设置'
 if key:
  if not re.fullmatch('[a-fA-F0-9-]{36}',key):return
  d=sessions/key
  try:name=(d/'name.txt').read_text(encoding='utf8')[:20]+'  '+key[:6]
  except OSError:return
 if (d/'parent.txt').exists() and not (d/'override').exists():
  parent=sessions/(d/'parent.txt').read_text().strip()
  for f in ['.wb-choice.json','.wb-review.json','.wb-lead.json']:
   atomic(d/f,json.loads((parent/f).read_text()))
 selected=key
 pinned=manual
 file=d/'.wb-choice.json'
 mode=d/'.wb-lead.json'
 reviewfile=d/'.wb-review.json'
 sessionbtn.config(text=('固定 · ' if pinned else '跟随任务 · ')+name+'  ▾')
 refresh()
 position()
def follow(force=False):
 global seen
 key=active_chat()
 if force or (not pinned and key!=seen):
  seen=key
  switch_chat(key,False)
def fillmenu():
 menu.delete(0,'end')
 menu.add_command(label='跟随最近提交任务的会话',command=lambda:follow(True))
 items=list(sessions.glob('*/name.txt'))
 for projects in [True,False]:
  menu.add_separator()
  for item in sorted(items):
   if (item.parent/'project.txt').exists()!=projects:continue
   try:name=item.read_text(encoding='utf8')[:25]
   except OSError:continue
   key=item.parent.name
   menu.add_command(label=name+('' if projects else ' · '+key[:8]),command=lambda k=key:switch_chat(k))
 if selected and (file.parent/'parent.txt').exists():
  menu.add_command(label='恢复继承项目设置',command=inherit)
def inherit():
 f=file.parent/'override'
 if f.exists():f.unlink()
 switch_chat((file.parent/'parent.txt').read_text().strip())
sessionbtn=tk.Menubutton(body,text='会话',font=('Microsoft YaHei UI',10,'bold'),bg='#e7eff8',fg='#183955',pady=6,cursor='hand2')
menu=tk.Menu(sessionbtn,tearoff=False,postcommand=fillmenu)
sessionbtn.config(menu=menu)
sessionbtn.pack(before=campus,fill='x',padx=10,pady=4)
def toggle():
 global expanded
 expanded=not expanded
 if expanded:body.pack(before=bar,fill='both',padx=1,pady=(0,1))
 else:body.pack_forget()
 arrow.config(text='▴' if expanded else '▾')
 refresh()
 position()
def choose(k):
 try:
  with tempfile.NamedTemporaryFile('w',dir=str(file.parent),delete=False) as f:json.dump({'model':k},f)
  os.replace(f.name,str(file));mark_override()
 except OSError as e:
  messagebox.showerror('保存失败',str(e),parent=root)
  return
 if expanded and not standalone:toggle()
 else:refresh()
for key,name,note in options:
 row=tk.Frame(body,cursor='hand2')
 row.pack(fill='x')
 mark=label(row,'',teal,white,10,True,width=3)
 mark.pack(side='left')
 txt=label(row,name,'#163844',white,10,pady=6,anchor='w')
 txt.pack(side='left')
 price=label(row,rates[key],teal if key=='hy4.1-flash' else '#25394a',white,10,True,width=7,anchor='e',padx=12)
 price.pack(side='right')
 tag=label(row,offers.get(key,'' if key=='auto' else note),'#4c6976',white,9,padx=6)
 tag.pack(side='right')
 rows[key]=(row,mark,txt,tag,price)
 for w in rows[key]:w.bind('<Button-1>',lambda e,k=key:choose(k))
footer=label(body,'','#47616c','#f2f6f8',9,anchor='w',justify='left',padx=14,pady=10)
footer.pack(fill='x')
def sync():
 global rates,stamp
 rates,stamp=daily()
 fresh=time.time()-stamp<86400
 for k,(row,mark,txt,tag,price) in rows.items():
  price.config(text=rates[k],fg=teal if fresh and rates[k]=='0.00×' else '#25394a')
  if k!='auto':tag.config(text='记录免费' if fresh and rates[k]=='0.00×' else '')
 footer.config(text=('每日参考倍率 · '+time.strftime('%m-%d %H:%M',time.localtime(stamp))+('' if fresh else ' · 旧缓存')) if stamp else '等待 WorkBuddy 更新倍率')
 refresh()
 if root.winfo_viewable():position()
 now=time.localtime()
 root.after(1000*(86401-now.tm_hour*3600-now.tm_min*60-now.tm_sec),sync)
import subprocess,threading,time
from ctypes import byref
from ctypes import wintypes as W
u.GetForegroundWindow.restype=W.HWND
u.GetAncestor.restype=W.HWND
kernel=ctypes.WinDLL('kernel32',use_last_error=True)
kernel.OpenProcess.restype=W.HANDLE
def ischat(h):
 pid=W.DWORD()
 u.GetWindowThreadProcessId(W.HWND(h),byref(pid))
 ph=kernel.OpenProcess(4096,False,pid.value)
 if not ph:return False
 try:
  buf=ctypes.create_unicode_buffer(1024)
  size=W.DWORD(1024)
  ok=kernel.QueryFullProcessImageNameW(W.HANDLE(ph),0,buf,byref(size))
  return ok and Path(buf.value).name.lower() in ('chatgpt.exe','codex.exe')
 finally:kernel.CloseHandle(W.HANDLE(ph))
target=None
active=False
box=(0,0,1200,800)
found=None
drag=None
try:dx,dy=map(float,json.loads(posfile.read_text()))
except Exception:dx,dy=.64,88
if not 0<dx<=1 or not 0<=dy<4000:dx,dy=.64,88
def layout(bounds,w,height,match,offx,offy):
 a,b,c,d=bounds
 x=round(a+(c-a)*offx)-w
 y=d-round(offy)-height
 return max(a+4,min(x,c-w-4)),max(b+4,min(y,d-height-4))
old=None
def position():
 global old
 if standalone:return
 root.update_idletasks()
 w,h=root.winfo_reqwidth(),root.winfo_reqheight()
 m=found
 valid=m and m[0]==target and m[3:5]==(box[2]-box[0],box[3]-box[1]) and time.monotonic()-m[5]<6
 x,y=layout(box,w,h,m[1:3] if valid else None,dx,dy)
 if old!=(x,y,w,h):
  old=(x,y,w,h)
  root.geometry('%dx%d+%d+%d'%(w,h,max(0,x),max(0,y)))
  root.update_idletasks()
  hwnd=u.GetAncestor(W.HWND(root.winfo_id()),2)
  if hwnd:
   u.SetWindowPos(W.HWND(hwnd),-1,x,y,w,h,0x10)
   g=ctypes.windll.gdi32
   g.CreateRoundRectRgn.restype=W.HANDLE
   region=g.CreateRoundRectRgn(0,0,w+1,h+1,18,18)
   if not u.SetWindowRgn(W.HWND(hwnd),W.HANDLE(region),True):g.DeleteObject(W.HANDLE(region))
def down(e):
 global drag
 drag=(e.x_root,e.y_root,old[0]+old[2],old[1]+old[3])
def move(e):
 global dx,dy
 if drag:
  a,b,c,d=drag
  if abs(e.x_root-a)+abs(e.y_root-b)<5:return
  l,t,r,bottom=box
  dx=min(r-4,max(l+old[2]+4,c+e.x_root-a))
  dx=(dx-l)/(r-l)
  dy=max(4,min(bottom-t-old[3]-4,bottom-(d+e.y_root-b)))
  position()
def remember():
 try:posfile.write_text(json.dumps([dx,dy]))
 except OSError:pass
def up(e):
 global drag
 if not drag:return
 a,b,c,d=drag
 drag=None
 if abs(e.x_root-a)+abs(e.y_root-b)<5:toggle()
 else:remember()
def reset(e=None):
 global dx,dy
 dx,dy=.64,88
 remember();position()
for w in (grab,title,bar,arrow):
 w.bind('<ButtonPress-1>',down)
 w.bind('<B1-Motion>',move)
 w.bind('<ButtonRelease-1>',up)
 w.bind('<Button-3>',reset)
root.bind('<Escape>',lambda e:toggle() if expanded else None)
last=(read(),enabled(),reviewer())
def poll():
 global target,active,box,old,last,expanded,drag
 fg=u.GetForegroundWindow()
 own=u.GetAncestor(W.HWND(root.winfo_id()),2)
 if fg and fg!=own and fg!=target and ischat(fg):target=fg
 active=bool(target and fg in (target,own) and u.IsWindowVisible(W.HWND(target)) and not u.IsIconic(W.HWND(target)))
 if active:
  r=W.RECT()
  u.GetWindowRect(W.HWND(target),byref(r))
  box=(r.left,r.top,r.right,r.bottom)
  active=r.right-r.left>330 and r.bottom-r.top>180
 if active:
  if not root.winfo_viewable():
   root.deiconify()
   old=None
  if showfile.exists():
   try:showfile.unlink()
   except OSError:pass
   if not expanded:toggle()
  if time.monotonic()-poll.checked>0.8:
   poll.checked=time.monotonic()
   if not expanded:follow()
   state=(read(),enabled(),reviewer())
   if state!=last:last=state;refresh()
  position()
 elif root.winfo_viewable():
  drag=None
  root.withdraw()
  if expanded:toggle()
 root.after(45 if active else 220,poll)
poll.checked=0
follow(True)
sync()
if test:
 campus.invoke()
 assert read()=='buaa' and body.pack_slaves()[0]==sessionbtn
 for n in ['a','b']:
  d=sessions/(n*36);d.mkdir(parents=True);(d/'name.txt').write_text(n)
  switch_chat(n*36);choose('buaa' if n=='a' else 'auto')
 switch_chat('a'*36);assert read()=='buaa'
 switch_chat('b'*36);assert read()=='auto'
 switch_chat('')
 print('session UI PASS')
 print('BUAA first button PASS')
 for key in buttons:
  buttons[key].invoke();assert reviewer()==key
 assert not enabled()
 assert quick.winfo_manager()=='pack' and '关' in quick.cget('text')
 quick.invoke();assert enabled() and '开' in quick.cget('text')
 lead_toggle();assert not enabled()
 snapshot=lambda:1/0
 assert daily()==(rates,stamp)
 print('lead toggle and daily cache PASS')
 print(stamp,[v.encode("ascii","ignore") for v in rates.values()])
 for k in names:
  toggle();assert expanded and rows[k][-1].cget('text')==rates[k]
  choose(k);assert read()==k and not expanded
 for model_id in names:
  choose(model_id)
  for review_id,btn in buttons.items():
   btn.invoke()
   assert ('自动选择' if model_id=='auto' else names[model_id]) in title.cget('text')
   assert btn.cget('text') in title.cget('text')
   assert [i for i,row in rows.items() if row[1].cget('text')]==[model_id]
   assert read()==model_id and reviewer()==review_id
 print('27 display combinations PASS')
 for a,b,w,h in [(0,0,2048,1213),(-1600,70,1450,870),(350,120,800,650)]:
  x,y=layout((a,b,a+w,b+h),350,38,None,.64,88)
  assert x+350==a+round(.64*w) and y+38==b+h-88
 print('dock resize/move PASS')
 assert ischat(None)==False
 print('PASS 9 choices, position, visibility guard')
 root.destroy();tmp.cleanup()
else:
 poll()
 root.mainloop()
