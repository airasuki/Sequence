"""Adapter to the unmodified BetterPlayList checkout. All client actions are explicit."""
import threading,re,time
import requests
from PySide6.QtCore import QThread,Signal
from upstream.src.infrastructure.ncm_api_client import NcmApiClient
from upstream.src.infrastructure.orpheus_inserter import OrpheusInserter
from upstream.src.infrastructure.playing_list_reader import PlayingListReader

def playlist_id(value):
    text=value.strip()
    if text.isdecimal():return text
    hit=re.search(r'(?:[?&]id=|playlist/)([0-9]+)',text)
    return hit.group(1) if hit else ''

def sync(api,key,progress):
    playlist=api.fetch(key,progress_callback=lambda i,n,*_:progress(f'读取歌曲  {i} / {n}'))
    result={}
    for t in playlist.songs:
        if str(t.id).isdecimal() and t.name:
            result[str(t.id)]=dict(id=str(t.id),title=t.name,artist=t.artist,duration=t.duration_ms/1000)
    return f'{playlist.name} · {key}',list(result.values())

def write(writer,reader,keys,replace,stop,progress):
    if not keys or any(not k.isdecimal() for k in keys):return '队列为空或歌曲编号无效'
    if stop.is_set():return '已取消'
    ready,err=writer.ensure_bridge()
    if not ready:return err or '连接网易云失败'
    if stop.is_set():return '已取消'
    if replace and not writer.clear_queue():return '未能确认清空，已停止写入'
    def report(i,n):
        if i%5==0 or i==n or i==1:progress(f'写入网易云  {i} / {n}')
    if not writer.insert(list(keys),progress_callback=report,stop_event=stop,play_first=replace):
        return '已停止，已写入的歌曲将保留' if stop.is_set() else (writer.last_error or '未完成写入')
    progress('核对网易云队列…')
    for delay in [.3,.6,1,1.5]:
        if stop.wait(delay):return '已停止核对'
        actual=[s['id'] for s in reader.read()]
        if replace and actual==list(keys):return f'已核对顺序 · 共 {len(keys)} 首'
        if not replace and len(actual)>=len(keys) and keys[0] in actual:
            start=actual.index(keys[0])
            if actual[start:start+len(keys)]==list(keys):return f'已找到连续队列 · {len(keys)} 首，原有歌曲可能已存在'
    return f'缓存匹配 {len(set(keys)&set(actual))}/{len(keys)} 首，未确认顺序，请检查网易云'

def read_retry(operation,progress,cancel):
    for attempt in range(3):
        if cancel.is_set():raise InterruptedError()
        try:return operation()
        except requests.exceptions.SSLError:raise
        except (requests.ConnectionError,requests.Timeout,requests.HTTPError) as exc:
            if isinstance(exc,requests.HTTPError) and getattr(exc.response,'status_code',0) not in (502,503,504):raise
            if attempt==2:raise
            progress(f'连接中断，正在重试 {attempt+1}/2…')
            if cancel.wait(.6*2**attempt):raise InterruptedError()

def explain(exc):
    if isinstance(exc,InterruptedError):return '读取已取消'
    if isinstance(exc,requests.exceptions.ProxyError):return '代理连接失败，请检查系统代理服务后重试'
    if isinstance(exc,requests.exceptions.SSLError):return '证书验证失败，请检查系统时间和网络证书'
    if isinstance(exc,requests.Timeout):return '网易云接口响应超时，请稍后重试'
    if isinstance(exc,requests.ConnectionError):return '连接网易云时中断，请检查网络或系统代理后重试'
    if isinstance(exc,requests.HTTPError):return f"网易云接口返回 HTTP {getattr(exc.response,'status_code','错误')}"
    if isinstance(exc,RuntimeError) and '登录' in str(exc):return '未检测到登录状态，请在网易云客户端确认登录'
    return '歌单读取失败 · '+type(exc).__name__

class Task(QThread):
    progress=Signal(str)
    result=Signal(object)
    def __init__(self,kind,arg):
        super().__init__();self.kind=kind;self.arg=arg;self.cancel=threading.Event()
    def run(self):
        try:
            if self.kind=='batch':
                data=write(OrpheusInserter(),PlayingListReader(),*self.arg,self.cancel,self.progress.emit)
            elif self.kind=='account':
                api=NcmApiClient.from_local_client()
                items=read_retry(api.get_user_playlists,self.progress.emit,self.cancel)
                data=[dict(id=str(p.id),name=p.name,count=p.track_count) for p in items]
            else:
                key,use_account=self.arg
                api=NcmApiClient.from_local_client() if use_account else NcmApiClient()
                data=read_retry(lambda:sync(api,key,self.progress.emit),self.progress.emit,self.cancel)
            self.result.emit((self.kind,data))
        except Exception as e:
            self.result.emit(('error',explain(e) if self.kind!='batch' else '批量操作失败，请检查网易云队列。'+type(e).__name__))

