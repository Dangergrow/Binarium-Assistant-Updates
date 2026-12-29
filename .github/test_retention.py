import unittest
from retention import cleanup

class Retention(unittest.TestCase):
    def setUp(self):
        full='BinariumAssistant-v23.1.0-Full-Windows-x64.zip'
        self.rows=[dict(tag_name='v'+v,id=i,draft=False,prerelease=False) for i,v in enumerate(
            ('23.1.0','9.0.0','23.0.0','23.2.0','20.0.0','20.1.0','other'),1)]
        self.rows[4]['draft']=True
        self.rows[5]['prerelease']=True
        self.latest=dict(self.rows[0],target_commitish='master',assets=[dict(name=n,digest='sha256:'+'1'*64,size=100,state='uploaded')
                                                      for n in ('app','update.json',full,full+'.sha256','SHA256SUMS.txt')])
        self.deleted=[]
    def api(self,path,delete=False):
        if path=='commits/main':return dict(sha='master')
        if path=='releases/latest':return self.latest
        if '?' in path:return [self.rows[:2],self.rows[2:]]
        row=next(x for x in self.rows if x['id']==int(path.split('/')[-1]))
        if delete:self.deleted.append(row['id']);self.rows.remove(row)
        return row
    def clean(self,sha='master'):
        cleanup(sha,'v23.1.0',{'app':'1'*64,'update.json':'1'*64},self.api)
    def test_keep_newer_tags_drafts_and_previews(self):
        self.clean()
        self.clean()
        self.assertEqual(self.deleted,[2,3])
    def test_fail_closed(self):
        with self.assertRaises(RuntimeError):self.clean('stale')
        self.latest['assets'][0]['digest']='bad'
        with self.assertRaises(RuntimeError):self.clean()
        self.assertEqual(self.deleted,[])
    def test_latest_switch(self):
        self.latest['tag_name']='v24.0.0'
        with self.assertRaises(RuntimeError):self.clean()
        self.assertEqual(self.deleted,[])
if __name__=='__main__':unittest.main()
