import os,sys,base64,json,subprocess,ctypes,time,asyncio,winreg,psutil
from pathlib import Path
from ctypes import wintypes
from PySide6.QtCore import QThread,Signal
from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager
from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status

CACHE=Path(os.environ['LOCALAPPDATA'])/'Netease/CloudMusic/webdata/file/playingList'
def client():
    try:
        path=winreg.QueryValue(winreg.HKEY_CLASSES_ROOT,r'orpheus\shell\open\command').split('"')[1]
        if Path(path).is_file() and Path(path).name.lower()=='cloudmusic.exe':return path
    except (OSError,IndexError):pass
    return ''
def pids():
    return {p.pid for p in psutil.process_iter(['name']) if (p.info['name'] or '').lower()=='cloudmusic.exe'}
def launch(path):
    if not Path(path).is_file() or Path(path).name.lower()!='cloudmusic.exe':raise ValueError('请选择 cloudmusic.exe')
    if not pids():subprocess.Popen([path])
def play(key):
    if not str(key).isdecimal():raise ValueError('无效歌曲编号')
    data=json.dumps(dict(type='song',id=int(key),cmd='play'),separators=(',',':'))
    os.startfile('orpheus://'+base64.b64encode(data.encode()).decode())
def autorun(on):
    cmd=[sys.executable] if getattr(sys,'frozen',False) else [str(Path(sys.executable).with_name('pythonw.exe')),str(Path(__file__).with_name('app.py'))]
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Run',0,winreg.KEY_SET_VALUE) as k:
        if on:winreg.SetValueEx(k,'SequenceMusicAssistant',0,winreg.REG_SZ,subprocess.list2cmdline(cmd+['--watch']))
        else:
            try:winreg.DeleteValue(k,'SequenceMusicAssistant')
            except FileNotFoundError:pass
def window(ids):
    result=[]
    u=ctypes.windll.user32
    @ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    def visit(h,_):
        pid=wintypes.DWORD()
        u.GetWindowThreadProcessId(h,ctypes.byref(pid))
        if pid.value in ids:
            buf=ctypes.create_unicode_buffer(1024)
            u.GetWindowTextW(h,buf,1024)
            if ' - ' in buf.value:result.append(buf.value)
        return True
    u.EnumWindows(visit,0)
    if not result:return '',''
    return result[0].rsplit(' - ',1)
class Monitor(QThread):
    update=Signal(object)
    def run(self):
        import comtypes
        from pycaw.pycaw import AudioUtilities,IAudioMeterInformation
        comtypes.CoInitialize()
        try:asyncio.run(self.poll(AudioUtilities,IAudioMeterInformation))
        finally:comtypes.CoUninitialize()
    async def poll(self,au,meter):
        m=None;retry=0;audio=[];step=0
        while not self.isInterruptionRequested():
            ids=pids()
            data=dict(running=bool(ids),source='未连接' if not ids else '等待播放',active=False,title='',artist='',pos=None,duration=0)
            if ids:
                try:
                    if not m and time.time()>retry:
                        retry=time.time()+30;m=await asyncio.wait_for(Manager.request_async(),3)
                    for s in m.get_sessions() if m else []:
                        if not any(k in s.source_app_user_model_id.lower() for k in ['cloudmusic','neteasecloudmusic','网易云音乐']):continue
                        media=await asyncio.wait_for(s.try_get_media_properties_async(),2)
                        if not media or not media.title:continue
                        tl=s.get_timeline_properties()
                        data.update(source='系统媒体',active=s.get_playback_info().playback_status==Status.PLAYING,title=media.title,artist=media.artist,pos=tl.position.total_seconds(),duration=tl.end_time.total_seconds())
                        break
                except Exception:m=None
                if not data['title']:
                    title,artist=window(ids)
                    try:
                        if not audio or step%6==0:
                            audio=[s._ctl.QueryInterface(meter) for s in au.GetAllSessions() if s.ProcessId in ids]
                        audible=any(a.GetPeakValue()>0.00001 for a in audio)
                        if title and audio:data.update(source='音频估算',title=title,artist=artist,active=audible)
                    except Exception:audio=[]
            self.update.emit(data);step+=1
            for _ in range(8 if ids else 20):
                if self.isInterruptionRequested():return
                await asyncio.sleep(.1)

