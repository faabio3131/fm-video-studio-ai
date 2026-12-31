"""Validate local render evidence; skip publication and any network calls."""
import json,hashlib,sys
from pathlib import Path
def validate(report):
    assert report['status']=='PENDING_HUMAN_REVIEW'
    assert report['published'] is False
    assert report['paid_api_cost_brl']==0
    assert (report['width'],report['height'],report['fps'])==(1920,1080,'30/1')
    rows=report['chapters'];assert [c['chapter'] for c in rows]==list(range(1,22))
    frames=0;shots=0;heroes=[]
    for c in rows:
        assert c['start_frame']==frames
        s=0
        for x in c['shots']:
            assert x['start_frame']==s and x['end_frame']>s
            assert x['end_frame']-s<= (90 if c['chapter']==1 else 150)
            if x['code'].startswith('hero'):heroes.append((c['chapter'],x['end_frame']-s))
            s=x['end_frame'];shots+=1
        assert s==c['frames']
        frames+=s;assert c['end_frame']==frames
    assert frames==int(report['frames'])
    assert abs(report['duration']-frames/30)<.15
    assert shots==report['shot_count']==len(report['motion'])
    assert all(s['moving_frame_changes']>0 for s in report['motion'])
    assert {c:sum(n for i,n in heroes if i==c) for c in (5,14,18)}=={5:300,14:300,18:300}
    return {'chapters':len(rows),'shots':shots,'frames':frames,'hero_frames':sum(n for _,n in heroes),'duration_s':report['duration']}
if __name__=='__main__':
    p=Path(sys.argv[1]);r=json.loads(p.read_text());print(validate(r))
    video=p.parent/'ketverso_ep01_1080p_V3_REVISAR.mp4'
    if video.exists():assert hashlib.sha256(video.read_bytes()).hexdigest()==r['sha256']
