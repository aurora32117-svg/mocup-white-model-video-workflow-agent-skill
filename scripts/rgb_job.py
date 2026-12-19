"""SceneBuilder RGB handoff. Set RGB_HOME to the local RGBMoCap installation."""
import argparse,json,subprocess as sp,sys,os,msvcrt,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RGB=Path(os.environ['RGB_HOME']).resolve()
def run(*args):
    p=sp.run([str(a) for a in args],capture_output=True,encoding='utf8',errors='replace')
    if p.returncode: raise RuntimeError((p.stderr or p.stdout)[-450:])
    return p.stdout.strip()
def gpu():
    try:
        print('GPU free,total MiB:',run('nvidia-smi','--query-gpu=memory.free,memory.total','--format=csv,noheader,nounits'))
        print('Compute:',sorted({Path(v).name for v in run('nvidia-smi','--query-compute-apps=process_name','--format=csv,noheader').splitlines()})[:15] or 'none')
    except (OSError,RuntimeError): print('GPU status unknown')
def cli(args,log=None):
    cmd=[RGB/'runtime/python.exe','-I','-X','utf8','-u','-B',RGB/'cli_boot.py',*args,'--json']
    if log:
        with log.open('x',encoding='utf8') as out:
            p=sp.run(cmd,stdout=out,stderr=sp.STDOUT)
        raw=log.read_text(encoding='utf8',errors='replace')
        if p.returncode: raise RuntimeError(str(log)+' '+raw[-400:])
    else:raw=run(*cmd,'--dry-run')
    for line in reversed(raw.splitlines()):
        if line.startswith('{'):
            obj=json.loads(line)
            if not obj.get('ok'):raise RuntimeError(str(obj)[-400:])
            return obj
    raise RuntimeError(raw[-400:] or 'No CLI result')
def summary(p):
    if not (p/'project.json').is_file():raise ValueError('Select the RGB project folder')
    meta=json.loads((p/'project.json').read_text(encoding='utf-8-sig'))
    print('RGB source:',meta.get('source',{}).get('path'))
    for m in p.glob('*/people.json'):
        people=json.loads(m.read_text(encoding='utf-8-sig'))['people']
        print(m.parent.name,len(people),'tracks')
        for q in people[:16]:
            print(q['id'],q.get('name'),[(t.get('first'),t.get('end')) for t in q.get('takes',[])][:12])
    print('BVH files:',sum(1 for x in p.rglob('*.bvh')))
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('mode',choices=['manual','auto'])
    ap.add_argument('video',type=Path)
    ap.add_argument('--project',type=Path)
    ap.add_argument('--upper',action='store_true',help='Only for confirmed vertically stacked reference')
    ap.add_argument('--body-only',action='store_true')
    ap.add_argument('--execute',action='store_true')
    a=ap.parse_args()
    v=a.video.resolve(strict=True)
    if a.mode=='manual' and not a.project:ap.error('manual needs --project')
    if a.mode=='auto' and a.project:ap.error('auto creates a fresh workspace')
    ff=RGB/'tools/bin'
    print(run(ff/'ffprobe.exe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_frames,duration','-of','csv=p=0',v))
    gpu()
    if a.project:
        src=a.project.resolve(strict=True)
        summary(src)
    job=ROOT/'output'/'jobs'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    dest=job/'RGB' if a.execute else ROOT/'output'/job.name
    if a.execute:
        job.mkdir(parents=True)
        print('job:',job,flush=True)
        if a.upper:
            run(ff/'ffmpeg.exe','-v','error','-n','-i',v,'-vf','crop=iw:ih/2:0:0','-fps_mode','passthrough','-an','-c:v','libx264','-crf','12',job/'reference.mp4')
            v=job/'reference.mp4'
    if a.project:
        args=['project','copy',src,'--output',dest]
    else:
        args=['reconstruct',v,'--model','flowhmr','--project',dest,'--compute','low_memory','--find-person','--no-rife','--preset','weak','--auto-floor','--no-hand-lock']
        if a.body_only:args+=['--camera-interval','-1']
    plan=cli(args)
    print('plan:',plan.get('stages','copy'),'missing:',plan.get('missing_models',[]))
    if not a.execute:return
    if plan.get('missing_models'):raise RuntimeError('Missing model. Review body-only plan before retry.')
    if not a.project:
        lock=(job.parent/'gpu.lock').open('a+b')
        lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    result=cli(args,job/'rgb.log')
    print('saved:',dest)
    summary(dest)
if __name__=='__main__':
    try:main()
    except Exception as e:sys.exit(str(e))


