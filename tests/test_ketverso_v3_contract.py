import importlib.util
import unittest
import copy
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'projects/ketverso_ep01/v3/validate_v3.py'
S=importlib.util.spec_from_file_location('validate_v3',P);M=importlib.util.module_from_spec(S);S.loader.exec_module(M)
def synthetic():
    rows=[];frames=0;motion=[]
    for i in range(1,22):
        n=300 if i in (5,14,18) else 90
        spans=[(0,150),(150,300)] if n==300 else [(0,90)]
        shots=[{'start_frame':a,'end_frame':b,'code':f'hero{i:02}:clip:original' if n==300 else 'room:child:eye'} for a,b in spans]
        rows.append({'chapter':i,'start_frame':frames,'end_frame':frames+n,'frames':n,'shots':shots})
        motion.extend({'moving_frame_changes':1} for _ in shots);frames+=n
    return dict(status='PENDING_HUMAN_REVIEW',published=False,paid_api_cost_brl=0,width=1920,height=1080,fps='30/1',chapters=rows,frames=str(frames),duration=frames/30,shot_count=len(motion),motion=motion)
class V3Contract(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(M.validate(synthetic())['chapters'],21)
    def test_static_rejected(self):
        r=synthetic();r['motion'][0]['moving_frame_changes']=0
        with self.assertRaises(AssertionError):M.validate(r)
    def test_publication_rejected(self):
        r=synthetic();r['published']=True
        with self.assertRaises(AssertionError):M.validate(r)
    def test_timeline_gap_rejected(self):
        r=synthetic();r['chapters'][2]['start_frame']+=1
        with self.assertRaises(AssertionError):M.validate(r)
