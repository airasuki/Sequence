import unittest,threading
from unittest.mock import Mock
from types import SimpleNamespace as Obj
from integration import write,sync,playlist_id,read_retry,explain
import requests

class ReadTests(unittest.TestCase):
    def setUp(self):
        self.cancel=Mock()
        self.cancel.is_set.return_value=False
        self.cancel.wait.return_value=False
        self.report=Mock()
    def test_transient_disconnect(self):
        op=Mock(side_effect=[requests.ConnectionError(),requests.Timeout(),[1]])
        self.assertEqual(read_retry(op,self.report,self.cancel),[1])
        self.assertEqual(self.report.call_count,2)
    def test_stop_after_three(self):
        op=Mock(side_effect=requests.ConnectionError())
        self.assertRaises(requests.ConnectionError,read_retry,op,self.report,self.cancel)
        self.assertEqual(op.call_count,3)
    def test_permanent_errors(self):
        for err in [requests.exceptions.SSLError(),requests.HTTPError(response=Obj(status_code=403)),RuntimeError('未检测到登录')]:
            op=Mock(side_effect=err)
            self.assertRaises(type(err),read_retry,op,self.report,self.cancel)
            self.assertEqual(op.call_count,1)
    def test_cancel_during_backoff(self):
        self.cancel.wait.return_value=True
        op=Mock(side_effect=requests.Timeout())
        self.assertRaises(InterruptedError,read_retry,op,self.report,self.cancel)
        self.assertEqual(op.call_count,1)
    def test_proxy_message(self):
        msg=explain(requests.exceptions.ProxyError('private'))
        self.assertIn('代理',msg)
        self.assertNotIn('private',msg)
class Integration(unittest.TestCase):
    def setUp(self):
        self.writer=Mock()
        self.writer.ensure_bridge.return_value=(True,'')
        self.writer.insert.return_value=True
        self.writer.clear_queue.return_value=True
        self.reader=Mock()
        self.keys=('19','7','11')
        self.reader.read.return_value=[{'id':k} for k in self.keys]
        self.stop=threading.Event()
    def run_write(self,replace):
        return write(self.writer,self.reader,self.keys,replace,self.stop,lambda msg:None)
    def test_append(self):
        self.assertIn('连续',self.run_write(False))
        self.writer.clear_queue.assert_not_called()
        self.assertEqual(self.writer.insert.call_args.args[0],list(self.keys))
        self.assertFalse(self.writer.insert.call_args.kwargs['play_first'])
    def test_replace(self):
        self.assertIn('已核对',self.run_write(True))
        self.writer.clear_queue.assert_called_once()
        self.assertTrue(self.writer.insert.call_args.kwargs['play_first'])
    def test_failed_bridge(self):
        self.writer.ensure_bridge.return_value=(False,'failed')
        self.assertEqual('failed',self.run_write(True))
        self.writer.clear_queue.assert_not_called()
    def test_clear_failure(self):
        self.writer.clear_queue.return_value=False
        self.assertIn('停止',self.run_write(True))
        self.writer.insert.assert_not_called()
    def test_cancel(self):
        self.stop.set()
        self.assertIn('取消',self.run_write(True))
        self.writer.clear_queue.assert_not_called()
    def test_unverified(self):
        self.reader.read.return_value.reverse()
        self.assertIn('未确认顺序',self.run_write(True))
    def test_source(self):
        api=Mock()
        t=Obj(id=3,name='Cloud',artist='Echo',duration_ms=190000)
        api.fetch.return_value=Obj(name='test',songs=[t,t])
        name,rows=sync(api,'222',print)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['duration'],190)
        self.assertEqual('222',playlist_id('https://music.163.com/#/playlist?id=222&uid=1'))
        self.assertFalse(playlist_id('oops'))

