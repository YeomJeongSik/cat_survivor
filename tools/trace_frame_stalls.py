"""Attribute slow frames to game work, GC, presentation, logging or sleep."""
import argparse
import ctypes
import gc
import json
from pathlib import Path
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native
from game.model import World
from tools.measure_balance import build,gear,inputs,quantiles,snapshot
from tools.balance_soak import memory_mb


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds',type=float,default=300)
    parser.add_argument('--pacing',choices=('vsync','sleep'),default='vsync')
    parser.add_argument('--logging',choices=('deferred','sampled'),default='deferred')
    parser.add_argument('--character',default='ninja')
    parser.add_argument('--renderer',default='',help='request an already installed SDL renderer')
    parser.add_argument('--gc-disabled',action='store_true')
    parser.add_argument('--legacy-cache',action='store_true',help='reproduce the previous 300-label bulk deletion inside this test only')
    parser.add_argument('--tag',default='trace_native')
    args=parser.parse_args()
    out=ROOT/'output/balance_v2'
    out.mkdir(parents=True,exist_ok=True)
    path=out/f'{args.tag}.json'
    result=dict(conditions=vars(args),hashes=snapshot(),gc=[],slow_frames=[],samples=[],completed=False)
    phase='initialization'
    frame=0
    collecting={}
    def gc_event(event,info):
        gen=info['generation']
        if event=='start':
            collecting[gen]=(time.perf_counter(),phase,frame)
        else:
            start,where,number=collecting.pop(gen,(time.perf_counter(),phase,frame))
            duration=(time.perf_counter()-start)*1000
            if duration>=1 or gen==2:
                result['gc'].append(dict(frame=number,generation=gen,phase=where,ms=duration,
                    collected=info['collected'],uncollectable=info['uncollectable']))
    def save():
        tmp=path.with_suffix('.tmp')
        tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        tmp.replace(path)
    if args.renderer:p.SDL_SetHint(b'SDL_RENDER_DRIVER',args.renderer.encode())
    p.open_canvas(1136,640,sync=args.pacing=='vsync')
    p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,1136,640)
    gc_was_enabled=gc.isenabled()
    try:
        renderer=p.SDL_RendererInfo()
        p.SDL_GetRendererInfo(native.renderer,ctypes.byref(renderer))
        result['renderer']=dict(name=renderer.name.decode(),flags=renderer.flags,
            vsync=bool(renderer.flags&p.SDL_RENDERER_PRESENTVSYNC))
        display=p.SDL_DisplayMode()
        if p.SDL_GetCurrentDisplayMode(p.SDL_GetWindowDisplayIndex(native.window),ctypes.byref(display))==0:
            result['display']=dict(width=display.w,height=display.h,refresh_hz=display.refresh_rate)
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                if args.legacy_cache:
                    class LegacyLabels(dict):
                        def pop(self,key):
                            value=super().pop(key)
                            super().clear()
                            return value
                    app.art.labels=LegacyLabels(app.art.labels)
                app.show_play()
                w=World(17,character_id=args.character,skills=build(args.character,50)['skills'],bonuses=gear('legendary'))
                w.time=480;w.next_spawn_at=480.25;w.next_bandage_at=510
                w.cat.invincible=args.seconds+1
                for _ in range(100):w.collect_churu()
                app.world=w
                result['audio_available']=app.audio.available
                originals={}
                detail={}
                def instrument(owner,name,key):
                    original=getattr(owner,name)
                    originals[(owner,name)]=original
                    def call(*a,**kw):
                        started=time.perf_counter()
                        try:return original(*a,**kw)
                        finally:
                            elapsed=(time.perf_counter()-started)*1000
                            detail[key]=detail.get(key,0)+elapsed
                            detail[key+'_calls']=detail.get(key+'_calls',0)+1
                            if elapsed>=5:detail.setdefault('slow_calls',[]).append(dict(api=key,ms=elapsed))
                    setattr(owner,name,call)
                instrument(w,'update','model')
                instrument(p,'TTF_RenderUTF8_Blended','text_raster')
                instrument(p,'SDL_CreateTextureFromSurface','text_texture')
                instrument(native,'SDL_DestroyTexture','texture_destroy')
                for owner in (p,native):
                    for name in ('SDL_SetTextureScaleMode','SDL_RenderCopy','SDL_RenderCopyEx',
                                 'SDL_RenderDrawLine','SDL_RenderDrawPoint','SDL_RenderFillRect',
                                 'SDL_RenderSetViewport','SDL_SetTextureColorMod'):
                        if hasattr(owner,name):instrument(owner,name,name)
                gc.callbacks.append(gc_event)
                if args.gc_disabled:gc.disable()
                started=previous=time.perf_counter()
                next_sample=60
                times={key:[] for key in ('frame','cpu','bot','update','draw','present','logging','sleep','oversleep')}
                stopped=False
                while True:
                    begin=time.perf_counter()
                    elapsed=begin-started
                    if elapsed>=args.seconds:break
                    phase='events'
                    event=p.SDL_Event()
                    while p.SDL_PollEvent(ctypes.byref(event)):
                        if event.type==p.SDL_QUIT:stopped=True
                    if stopped:break
                    gap=(begin-previous)*1000
                    previous=begin
                    cpu=time.process_time()
                    row=dict(frame=frame,elapsed=elapsed,gap=gap,
                        focus=bool(p.SDL_GetWindowFlags(native.window)&p.SDL_WINDOW_INPUT_FOCUS))
                    detail={}
                    def stage(name,operation):
                        nonlocal phase
                        phase=name
                        start=time.perf_counter()
                        value=operation()
                        row[name]=(time.perf_counter()-start)*1000
                        return value
                    app.keys=stage('bot',lambda:inputs(w))
                    app.world_mouse=w.aim
                    stage('update',lambda:app.update(min(gap/1000,.25)))
                    stage('draw',app.draw)
                    stage('present',p.update_canvas)
                    row['logging']=0
                    if elapsed>=next_sample:
                        phase='logging'
                        log_start=time.perf_counter()
                        result['samples'].append(dict(elapsed=elapsed,
                            metrics={k:quantiles(v) for k,v in times.items()},**memory_mb()))
                        if args.logging=='sampled':
                            save()
                            print(f'TRACE elapsed={elapsed:.1f} frames={frame}',flush=True)
                        row['logging']=(time.perf_counter()-log_start)*1000
                        next_sample+=60
                    phase='sleep'
                    requested=max(0,1/60-(time.perf_counter()-begin)) if args.pacing=='sleep' else 0
                    sleep_start=time.perf_counter()
                    if requested:time.sleep(requested)
                    row['sleep']=(time.perf_counter()-sleep_start)*1000
                    row['oversleep']=max(0,row['sleep']-requested*1000)
                    row['frame']=(time.perf_counter()-begin)*1000
                    row['cpu']=(time.process_time()-cpu)*1000
                    row['number']=frame
                    row['details']=detail
                    if elapsed>5:
                        for key in times:times[key].append(row[key])
                        if row['frame']>40 or gap>40 or row['logging']>20:
                            result['slow_frames'].append(row)
                    frame+=1
                    phase='recording'
                result.update(completed=not stopped,elapsed_seconds=time.perf_counter()-started,
                    frames=frame,metrics={k:quantiles(v) for k,v in times.items()},final_memory=memory_mb())
                phase='finalizing'
                save()
                print(f'TRACE COMPLETE: {path}',flush=True)
            finally:
                if gc_event in gc.callbacks:gc.callbacks.remove(gc_event)
                if gc_was_enabled:gc.enable()
                for (owner,name),original in originals.items():setattr(owner,name,original)
                app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
