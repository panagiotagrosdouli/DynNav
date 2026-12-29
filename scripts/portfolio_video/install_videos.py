"""Install verified videos and update the contribution/root links as one change."""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('videos',type=Path)
    a=p.parse_args()
    root=Path(__file__).resolve().parents[2]
    report=json.loads((a.videos/'manifest.json').read_text())
    tracker_path=root/'docs/research_tasks.json'
    tracker=json.loads(tracker_path.read_text())
    rows={r['id']:r for r in report['robots']}
    if set(rows)!={t['id'] for t in tracker['tracks']} or len(rows)!=26 or sum(r['frames'] for r in rows.values())!=896:
        raise ValueError('incomplete video report')
    if report['run']!=49300308130 or report['revision']!='f2bd868e22609e954b80ee30cb47f7026350839a':
        raise ValueError('incorrect run')
    for t in tracker['tracks']:
        rid=t['id']
        row=rows[rid]
        src=a.videos/rid
        for ext in ('gif','mp4'):
            if digest(src/f'simulation.{ext}')!=row[f'{ext}_sha256']:
                raise ValueError(f'{rid} {ext} checksum')
        d=root/t['directory']
        old=json.loads((d/'robot/rendered.json').read_text())
        if row['artifact']!=old['artifact'] or row['mcap_sha256']!=old['mcap_sha256'] or row['frames']!=old['topics'][f'/model/{rid.lower()}/scene_camera']:
            raise ValueError(f'{rid} bag mismatch')
    for t in tracker['tracks']:
        rid=t['id']
        row=rows[rid]
        d=root/t['directory']
        for filename in ('simulation.gif','simulation.mp4','simulation_video.json'):
            shutil.copyfile(a.videos/rid/filename,d/'robot'/filename)
        for rel in ('README.md','README_GR.md','robot/README.md'):
            f=d/rel
            c=f.read_text()
            prefix='' if rel.startswith('robot/') else 'robot/'
            pattern=r'!\[[^\n]*\]\('+re.escape(prefix)+r'rendered\.gif\)'
            match=re.search(pattern,c)
            if not match:
                raise ValueError(f'old preview missing: {f}')
            if rel=='README_GR.md':
                text=f'![{rid} πραγματική καταγραφή Gazebo]({prefix}simulation.gif)\n\n[Βίντεο MP4]({prefix}simulation.mp4) · [Προέλευση {row["frames"]} καρέ]({prefix}simulation_video.json) · [Παλαιό δείγμα πέντε καρέ]({prefix}rendered.gif). Η πλήρης καταγραφή αφορά τον έλεγχο κίνησης, όχι τη χωριστή αλγοριθμική αποστολή.'
            else:
                text=f'![{rid} original Gazebo camera recording]({prefix}simulation.gif)\n\n[Watch MP4]({prefix}simulation.mp4) · [Provenance of {row["frames"]} frames]({prefix}simulation_video.json) · [Original five-frame sample]({prefix}rendered.gif). This is motion commissioning, not the separate algorithm-specific mission.'
            c=c[:match.start()]+text+c[match.end():]
            c=c.replace('The GIF contains five original frames from motion commissioning, not a video of the separate algorithm-specific mission.','The linked five-frame sample is retained; the new GIF and MP4 use the complete recorded camera stream, not the separate algorithm-specific mission.')
            c=c.replace('Το GIF είναι πέντε αυθεντικά καρέ από τον έλεγχο κίνησης, όχι βίντεο της χωριστής αλγοριθμικής αποστολής.','Το αρχικό δείγμα πέντε καρέ διατηρείται· τα νέα GIF και MP4 προέρχονται από ολόκληρη την καταγεγραμμένη ροή κάμερας, όχι τη χωριστή αλγοριθμική αποστολή.')
            f.write_text(c)
        t['portfolio_documentation']['preview']=t['directory']+'/robot/simulation.gif'
        t['portfolio_documentation']['video']=t['directory']+'/robot/simulation.mp4'
        t['portfolio_documentation']['video_provenance']=t['directory']+'/robot/simulation_video.json'
        t['portfolio_documentation']['scope']='Verified full original observer-camera stream, motion commissioning not algorithm mission; separate measured method/result/limitations in README'
    tracker_path.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n')
    shutil.copyfile(a.videos/'manifest.json',root/'robots/simulation_video_manifest.json')
    for name in ('README.md','README_GR.md'):
        f=root/name
        c=f.read_text()
        # Change only the new portfolio's top section; preserve original historical links.
        boundary='## Canonical publication focus' if name=='README.md' else '## Ερευνητικό ερώτημα'
        pos=c.index(boundary)
        front,rest=c[:pos],c[pos:]
        for t in tracker['tracks']:
            old=t['directory']+'/robot/rendered.gif'
            new=t['directory']+'/robot/simulation.gif'
            front=front.replace(old,new)
            # Table clip links open MP4, thumbnail images keep animated GIF.
            front=front.replace(f'[Clip]({new})',f'[MP4]({t["directory"]}/robot/simulation.mp4)')
            front=front.replace(f'[Καταγραφή]({new})',f'[MP4]({t["directory"]}/robot/simulation.mp4)')
        front=front.replace('## Dedicated robot contributions — C01–C26','## Dedicated robot contributions — C01–C26\n\n[Complete recorded camera streams: 896 source frames / 26 MP4s](robots/simulation_video_manifest.json).')
        front=front.replace('## Ερευνητικά ρομπότ C01–C26','## Ερευνητικά ρομπότ C01–C26\n\n[Πλήρεις καταγραφές καμερών: 896 πρωτότυπα καρέ / 26 MP4](robots/simulation_video_manifest.json).')
        f.write_text(front+rest)
    index=root/'docs/CONTRIBUTION_PORTFOLIO.md'
    index.write_text(index.read_text()+'\n[Complete recorded scene-video manifest](../robots/simulation_video_manifest.json): 26 MP4/GIF pairs derived from the verified original MCAP camera streams.\n')
    print('Installed 26 verified MP4/GIF pairs and updated 78 robot/contribution READMEs.')

if __name__=='__main__':
    main()
