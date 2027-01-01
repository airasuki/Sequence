import unittest,tempfile,json,time
from pathlib import Path
from engine import *
from desktop import play,autorun
from unittest.mock import patch
import base64

class Tests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'db'
        self.lib=Library(self.path)
        self.rows=[dict(id=str(i),title=str(i),artist=str(i%12),duration=180) for i in range(1,2001)]
        self.lib.save('a',self.rows)
    def tearDown(self):self.lib.db.close()
    def test_restart(self):
        q=self.lib.arrange('a',DEFAULT)[2]
        self.assertEqual(2000,len(set(t['id'] for t in q)))
        for t in q[:50]:self.lib.record('a',t)
        self.lib.db.close();self.lib=Library(self.path)
        self.assertEqual(q[50:],self.lib.arrange('a',DEFAULT)[2])
        fresh=self.lib.arrange('a',DEFAULT,True)[2]
        self.assertEqual(len(fresh),1950)
        self.assertFalse(set(x['id'] for x in fresh)&set(x['id'] for x in q[:50]))
    def test_coverage(self):
        q=self.lib.arrange('a',DEFAULT)[2]
        with patch.object(self.lib,'record',wraps=self.lib.record):
            self.lib.db.execute("pragma synchronous=off")
            for t in q:self.lib.record('a',t)
        self.assertEqual(self.lib.arrange('a',DEFAULT)[2],[])
        self.lib.reset('a')
        n,r,q=self.lib.arrange('a',DEFAULT)
        self.assertEqual((n,len(q),sum(x['count'] for x in r)),(2,2000,2000))
    def test_all_modes(self):
        self.lib.save('large',self.rows+[dict(id=str(i),title='t',artist='a') for i in range(2001,5001)])
        for mode in range(5):
            q=self.lib.arrange('large',dict(DEFAULT,mode=mode),True)[2]
            self.assertEqual(len(set(x['id'] for x in q)),5000)
    def test_counter(self):
        c=Counter()
        for i in range(12):self.assertFalse(c.sample('s',True,i,180,30,i))
        for i in range(12,42):self.assertFalse(c.sample('s',False,140,180,30,i))
        self.assertEqual(c.elapsed,11)
        self.assertEqual(sum(c.sample('s',True,140+i,180,30,i+42) for i in range(40)),1)
        self.assertFalse(c.sample('other',True,None,90,30,222))
    def test_skip(self):
        self.lib.record('a',self.rows[0],'pass')
        n,rows,q=self.lib.arrange('a',DEFAULT)
        self.assertEqual((len(q),rows[0]['count']),(1999,0))
    def test_import(self):
        song=dict(id=123,name='Sunrise',artists=[{'name':'A'}],duration=180000)
        x=parse(json.dumps(dict(list=[song,song])))
        self.assertEqual(len(x),1)
        self.assertEqual(match(x,'Sunrise','A')['duration'],180)
        self.assertIsNone(match(x+x,'Sunrise','A'))
    def test_command(self):
        with patch('os.startfile') as start:
            play('123')
            self.assertEqual(json.loads(base64.b64decode(start.call_args.args[0].split('//')[1])),dict(cmd='play',type='song',id=123))
            self.assertRaises(ValueError,play,'x')
    def test_binding(self):
        with patch('winreg.OpenKey'),patch('winreg.SetValueEx') as setkey,patch('winreg.DeleteValue') as delete:
            autorun(True);self.assertIn('--watch',setkey.call_args.args[-1])
            autorun(False);self.assertEqual(delete.call_args.args[-1],'SequenceMusicAssistant')
if __name__=='__main__':unittest.main()
