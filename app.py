import os,sys,json,time,random,math,shutil,tempfile
from pathlib import Path
from PySide6.QtCore import *
from PySide6.QtGui import *
from PySide6.QtWidgets import QApplication,QSystemTrayIcon,QMenu,QFileDialog,QInputDialog,QColorDialog
from PySide6.QtQuick import QQuickWindow
from PySide6.QtQml import QQmlApplicationEngine
from PIL import Image,ImageOps,ImageFilter
from engine import Library,Counter,DEFAULT,MODES,parse,match
import desktop
from integration import Task,playlist_id

ROOT=Path(__file__).parent
demo='--demo' in sys.argv
smoke=False
test=demo or smoke
data=Path(tempfile.mkdtemp()) if test else Path(os.environ['LOCALAPPDATA'])/'SequenceMusic'
data.mkdir(exist_ok=True)
cfgfile=data/'settings.json'
def readcfg():
    c=dict(DEFAULT,name='',theme=0,accent='#cce6ff',wall='',blur=0,shade=62,opacity=85,link=0,sync=True,tray=True,path=desktop.client(),auto=False,
           uiOpacity=100,idleFade=True,idleSeconds=5,idleOpacity=5,fadeMs=400,showOnFollow=True)
    if cfgfile.exists():
        try:c.update(json.loads(cfgfile.read_text('utf8')))
        except ValueError:pass
    for obsolete in ('layout','dockLeft','cropX','cropY','zoom','follow'):c.pop(obsolete,None)
    return c

class Bridge(QObject):
    changed=Signal()
    notice=Signal(str)
    def __init__(self):
        super().__init__()
        self.c=readcfg();self.lib=Library(data/'music.db')
        self.status='未连接';self.current='';self.playing=False;self.bound=False
        self.counter=Counter();self.target='';self.pending=0;self.activeId='';self.running=False
        self.inTray=False
        self.missingSince=None
        self.startTimer=QTimer(self)
        self.startTimer.setSingleShot(True)
        self.startTimer.timeout.connect(self.start_if_idle)
        self.bg='';self.color=''
        self.task=None;self.cloud=[];self.job='';self.busy=False
        if demo:
            random.seed(31)
            rows=[dict(id=str(i+1),title=t,artist=['陈屿','North Pier','林夏','远山乐队','沈星河'][i%5],duration=221) for i,t in enumerate('潮汐来信 远山的轮廓 日落航线 白昼将尽 琥珀色的风 失重 漫长的午后 雨落在窗台 月亮以西 浮光 回声 海岸公路 旧胶片 蓝色时刻 第七个春天 秋分 夜色入海 林间'.split())]
            self.lib.save('海岸线',rows);self.c['name']='海岸线'
            for r in rows[:7]:self.lib.record('海岸线',r)
            self.status='演示模式'
        if not test and not self.lib.names() and desktop.CACHE.exists():
            try:self.lib.save('网易云播放队列',parse(desktop.CACHE.read_bytes()))
            except (ValueError,OSError,KeyError):pass
        if self.c['name'] not in self.lib.names():self.c['name']=next(iter(self.lib.names()),'')
        if self.c['wall']:self.wall()
        self.refresh()
    def save(self):
        tmp=cfgfile.with_suffix('.tmp');tmp.write_text(json.dumps(self.c,ensure_ascii=False),'utf8');tmp.replace(cfgfile)
    def refresh(self,shuffle=False):
        self.n,self.rows,self.queue=self.lib.arrange(self.c['name'],self.c,shuffle)
        self.history=self.lib.history(self.c['name'])
        self.changed.emit()
    @Property('QVariantMap',notify=changed)
    def state(self):
        return dict(self.c,busy=self.busy,cloud=self.cloud,names=self.lib.names(),modes=MODES,total=len(self.rows),done=sum(t['done'] for t in self.rows),round=self.n,heard=sum(t['count']>0 for t in self.rows),plays=sum(t['count'] for t in self.rows),queue=self.queue,history=self.history,rows=self.rows,status=self.status,current=self.current,playing=self.playing,bound=self.bound,bg=self.bg,color=self.color,activeId=self.activeId)
    def wall(self):
        f=data/'wall.png'
        self.bg='';self.color=''
        if not f.exists():return
        with Image.open(f) as im:
            img=im.convert('RGB')
            img.thumbnail((1920,1200))
            rgb=img.resize((1,1)).getpixel((0,0))
            self.color=QColor(*rgb).lighter(155).name()
            img.filter(ImageFilter.GaussianBlur(self.c['blur'])).save(data/'display.png')
        self.bg=QUrl.fromLocalFile(str(data/'display.png')).toString()+'?v='+str(time.time_ns())
    @Slot()
    def park(self):
        self.inTray=True
        self.startTimer.stop()
        tray.show()
        win.hide()
    def start_if_idle(self):
        if self.running and self.missingSince is None and not self.inTray and self.c['auto'] and not (self.playing or self.pending or self.busy or self.current):
            self.act('send','')
    def stop(self):
        self.startTimer.stop()
        self.bound=False;self.target='';self.pending=0
    def send(self,key=''):
        self.startTimer.stop()
        if not key:
            if not self.queue:
                self.stop();self.notice.emit('本轮已结束，请开始新一轮');return
            key=self.queue[0]['id']
        if test:self.notice.emit('预览模式不控制网易云');return
        desktop.play(key);self.target=key;self.bound=True;self.pending=time.monotonic()
        self.notice.emit('已请求播放，等待网易云确认')
    @Slot(str,str)
    def act(self,k,v):
        try:self.action(k,v)
        except Exception as e:self.notice.emit(str(e)[:110])
        self.changed.emit()
    progress=Signal(str)
    @Slot(object)
    def complete(self,outcome):
        kind,response=outcome
        self.busy=False
        if kind=='account':
            self.cloud=response
            msg=f'已读取 {len(response)} 个歌单'
        elif kind=='fetch':
            name,tracks=response
            old=self.lib.read(name)[1]
            if not tracks:msg='未读到歌曲，请检查权限'
            elif len(tracks)<len(old):
                msg='本次获取曲目少于本地，已保留原歌单'
            else:
                self.lib.save(name,tracks);self.c['name']=name;self.stop();self.refresh();self.save()
                msg=f'已导入 {len(tracks)} 首'
        else:msg=response
        self.progress.emit(msg);self.notice.emit(msg);self.changed.emit()
    def begin(self,kind,arg):
        if test:self.notice.emit('演示模式不会操作网易云');return
        if self.task and self.task.isRunning():return
        self.task=Task(kind,arg);self.task.result.connect(self.complete)
        self.task.progress.connect(self.progress)
        self.busy=True;self.progress.emit('正在连接网易云…');self.task.start()
    def action(self,k,v):
        if k=='cancel':
            if self.task:self.task.cancel.set()
            return
        if self.busy:self.notice.emit('请等待当前任务结束');return
        if k=='account':self.begin(k,None);return
        if k in ('fetch','public'):
            key=playlist_id(v)
            if not key:self.notice.emit('请输入歌单编号或含 id 的歌单链接');return
            self.begin('fetch',(key,k=='fetch'));return
        if k=='batch':
            if not self.queue:self.notice.emit('暂无待播放歌曲');return
            self.stop();self.begin(k,(tuple(r['id'] for r in self.queue),v=='replace'));return
        c=self.c
        if k=='import':
            tracks=parse(desktop.CACHE.read_bytes())
            name,ok=QInputDialog.getText(None,'保存当前网易云队列',f'共 {len(tracks)} 首。使用已有名称会更新曲目并保留进度。',text=c['name'] or '网易云播放队列')
            if not ok or not name.strip():return
            self.lib.save(name.strip(),tracks);c['name']=name.strip();self.stop();self.refresh()
        elif k=='select':
            c['name']=v;self.stop();self.refresh()
        elif k=='shuffle':self.refresh(True);self.notice.emit('已重新排列，保留本轮记录')
        elif k=='reset':self.lib.reset(c['name']);self.refresh(True);self.stop()
        elif k=='send':self.send(v)
        elif k=='stop':self.stop();self.notice.emit('已结束单曲跟踪，网易云继续播放')
        elif k=='next':
            if self.activeId:
                song=next((s for s in self.rows if s['id']==self.activeId),None)
                if song and not self.counter.counted:
                    self.lib.record(c['name'],song,'pass' if c['skip'] else 'skip')
                self.lib.rotate(c['name'],self.activeId);self.refresh()
            self.send()
        elif k=='launch':desktop.launch(c['path'])
        elif k=='path':
            p=QFileDialog.getOpenFileName(None,'选择网易云音乐','','cloudmusic.exe (cloudmusic.exe)')[0]
            if p:c['path']=p
        elif k=='image':
            p=QFileDialog.getOpenFileName(None,'选择背景图片','','图片 (*.png *.jpg *.jpeg *.webp *.bmp)')[0]
            if p:
                with Image.open(p) as im:
                    img=ImageOps.exif_transpose(im).convert('RGB');img.thumbnail((3000,2000));img.save(data/'wall.png')
                c.update(wall='wall.png');self.wall()
        elif k=='clear':c['wall']='';self.bg='';self.color=''
        elif k=='accent':
            color=QColorDialog.getColor()
            if color.isValid():c['accent']=color.name()
        elif k=='default':c['accent']=''
        elif k=='folder':os.startfile(data)
        elif k in c:
            val=json.loads(v)
            if k=='link' and not test and (val in (1,3) or c[k] in (1,3)):desktop.autorun(val in (1,3))
            c[k]=val
            if k=='blur' and c['wall']:self.wall()
            if k in ('mode','gap','cool','globalCool','newFirst'):self.refresh(True)
        self.save()
    @Slot(object)
    def sample(self,d):
        now=time.monotonic()
        # One missing process sample is not a new player session.
        if self.running and not d['running']:
            self.startTimer.stop()
            if self.missingSince is None:self.missingSince=now
            if now-self.missingSince<3:return
            self.stop()
            if self.c['sync'] and self.c['link']:
                if self.c['link'] in (1,3):
                    win.hide()
                    if not self.inTray:tray.hide()
                else:app.quit()
        if d['running']:
            self.missingSince=None
            if not self.running:
                if self.c['link'] in (1,3) and not test:
                    tray.show()
                    if self.c['showOnFollow'] and not self.inTray and not win.isVisible():show()
                if self.c['auto'] and not test and not self.inTray:self.startTimer.start(4000)
            if d['active'] or d['title']:self.startTimer.stop()
        self.running=d['running']
        song=match(self.rows,d['title'],d['artist'])
        key=song['id'] if song else ''
        status=d['source']+(' · 未匹配' if d['title'] and not song else '')
        dirty=(self.status,self.current,self.playing,self.activeId)!=(status,d['title'],d['active'],key)
        self.status,self.current,self.playing,self.activeId=status,d['title'],d['active'],key
        if self.pending:
            if key==self.target and d['active']:self.pending=0;dirty=True
            elif now-self.pending>15:
                self.stop();dirty=True;self.notice.emit('未确认播放，已结束单曲跟踪。请检查客户端和歌曲权限。')
        duration=d['duration'] or (song['duration'] if song else 0)
        pos=d['pos']
        # CloudMusic owns transitions. Observing a new track must never send PLAY.
        if self.bound and not self.pending and d['title'] and key!=self.target:
            self.stop();dirty=True
        if self.counter.sample((self.c['name'],key) if key else None,d['active'],pos,duration,self.c['threshold'],now) and song:
            self.lib.record(self.c['name'],song)
            self.lib.rotate(self.c['name'],key);self.refresh()
            if not self.queue and self.c['repeat'] and self.c['mode']==0:
                self.lib.reset(self.c['name']);self.refresh(True)
        elif dirty:self.changed.emit()

app=QApplication(sys.argv)
app.setOrganizationName('SequenceMusic');app.setApplicationName('Sequence')
app.setQuitOnLastWindowClosed(False)
from PySide6.QtNetwork import QLocalServer,QLocalSocket
server=QLocalServer()
if not test:
    tag='SequenceMusic-'+os.environ.get('USERNAME','')
    sock=QLocalSocket();sock.connectToServer(tag)
    if sock.waitForConnected(400):
        if '--watch' not in sys.argv:sock.write(b'open');sock.waitForBytesWritten(500)
        sys.exit()
    server.listen(tag)
b=Bridge()
engine=QQmlApplicationEngine()
engine.rootContext().setContextProperty('backend',b)
engine.load(QUrl.fromLocalFile(str(ROOT/'Main.qml')))
if not engine.rootObjects():sys.exit(1)
win=engine.rootObjects()[0]
class Activity(QObject):
    guard=0
    suppressed=False
    def eventFilter(self,obj,event):
        if obj is win and event.type()==QEvent.Show and b.inTray:
            QTimer.singleShot(0,lambda:win.hide() if b.inTray else None)
        if obj is win and event.type()==QEvent.MouseButtonRelease and self.suppressed:
            self.suppressed=False
            return True
        if obj is win and event.type() in (QEvent.MouseMove,QEvent.MouseButtonPress,
                QEvent.KeyPress,QEvent.Wheel,QEvent.TouchBegin,QEvent.WindowActivate,QEvent.Show):
            if win.property('resting'):self.guard=time.monotonic()+.15
            win.wake()
            if time.monotonic()<self.guard and event.type() in (QEvent.MouseButtonPress,QEvent.TouchBegin,QEvent.KeyPress):
                self.suppressed=event.type()==QEvent.MouseButtonPress
                return True
        return False
activity=Activity(win)
win.installEventFilter(activity)
icon=QIcon(str(ROOT/'icon.ico'))
app.setWindowIcon(icon);win.setIcon(icon)
tray=QSystemTrayIcon(icon);tray.setToolTip('Sequence')
menu=QMenu()
def show():
    b.inTray=False
    tray.show();win.showNormal();win.raise_();win.requestActivate()
def connected():
    s=server.nextPendingConnection()
    if s.bytesAvailable() or s.waitForReadyRead(150):
        if bytes(s.readAll())==b'open':show()
    s.deleteLater()
server.newConnection.connect(connected)
menu.addAction('打开 Sequence',show)
menu.addAction('继续播放',lambda:b.act('send',''))
menu.addAction('下一首',lambda:b.act('next',''))
menu.addAction('重新洗牌',lambda:b.act('shuffle',''))
menu.addSeparator();menu.addAction('退出 Sequence',app.quit)
tray.setContextMenu(menu)
tray.activated.connect(lambda why:show() if why==QSystemTrayIcon.Trigger else None)

if '--watch' not in sys.argv:
    win.show()
    if not test:tray.show()
    if b.c['link'] in (2,3) and not test:b.act('launch','')
if not demo:
    monitor=desktop.Monitor();monitor.update.connect(b.sample);monitor.start()
    def shutdown():
        monitor.requestInterruption()
        if b.task:b.task.cancel.set();b.task.wait()
        monitor.wait(9000)
    app.aboutToQuit.connect(shutdown)
if test:
    def capture():
        win.grabWindow().save(str(Path.cwd()/('preview.png' if demo else 'smoke.png')))
        win.setProperty('page',4)
        QTimer.singleShot(600,finish)
    def finish():
        if demo:win.grabWindow().save(str(Path.cwd()/'appearance.png'))
        print('OK',len(b.rows),ascii(b.status)) if sys.stdout else None
        app.quit()
    QTimer.singleShot(1900,capture)
sys.exit(app.exec())



