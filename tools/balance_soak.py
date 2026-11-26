"""Wall-clock SDL/audio soak with isolated saves; close the game window to stop."""
import argparse
import ctypes
from ctypes import wintypes
import json
import math
import os
from pathlib import Path
import platform
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.app import App,p,native,capture
from game.model import World
from measure_balance import build,gear,inputs,quantiles,snapshot


class Memory(ctypes.Structure):
    _fields_=[('cb',wintypes.DWORD),('faults',wintypes.DWORD)]+[
        (name,ctypes.c_size_t) for name in ('peak_working','working','peak_paged','paged',
        'peak_nonpaged','nonpaged','pagefile','peak_pagefile','private')]


def memory_mb():
    sample=Memory()
    sample.cb=ctypes.sizeof(sample)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.GetCurrentProcess.restype=wintypes.HANDLE
    psapi=ctypes.WinDLL('psapi',use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(Memory),wintypes.DWORD]
    if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),ctypes.byref(sample),sample.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return dict(working_mb=round(sample.working/1024**2,2),private_mb=round(sample.private/1024**2,2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds',type=float,default=1800)
    parser.add_argument('--tag',default='soak')
    parser.add_argument('--saturated',action='store_true',help='refill to the configured enemy cap; synthetic stress only')
    args=parser.parse_args()
    out=ROOT/'output/balance_v1'
    out.mkdir(parents=True,exist_ok=True)
    path=out/f'{args.tag}.json'
    report=dict(conditions=dict(seconds=args.seconds,real_wall_clock=True,rendering=True,audio=True,
        policy='invincible level-50 reactive bots, three legendary +0 items, 100 churu; stress only',
        modes='default first third, minimum next, desktop fullscreen final min(60 seconds, 5% duration)',
        concurrent_load='baseline measurement process may run initially; logged per minute',
        warmup='exclude 5 seconds after character or window-mode changes',
        human_play=False,low_end_hardware_verified=False,saturated=args.saturated),
        host=dict(os=platform.platform(),processor=platform.processor(),logical_cpus=os.cpu_count()),
        hashes=snapshot(),samples=[],completed=False)
    def save():
        temp=path.with_suffix('.tmp')
        temp.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        temp.replace(path)
    p.open_canvas(1136,640,sync=False)
    p.hide_lattice()
    p.SDL_RenderSetLogicalSize(native.renderer,1136,640)
    try:
        info=p.SDL_RendererInfo()
        if p.SDL_GetRendererInfo(native.renderer,ctypes.byref(info))==0:
            report['host']['renderer']=info.name.decode()
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as folder:
            app=App(folder)
            try:
                app.show_play()
                started=previous=time.perf_counter()
                next_sample=60
                current_character=current_mode=None
                work=[]
                gaps=[]
                frames=peak_enemies=peak_projectiles=peak_orbs=0
                warm_until=started+5
                closed=False
                characters=('nabi','black','ninja','baby','witch')
                def sample(elapsed):
                    row=dict(elapsed=round(elapsed,2),character=current_character,mode=current_mode,
                        frames=len(work),work_ms=quantiles(work),frame_gap_ms=quantiles(gaps),
                        frames_over_50_ms=sum(t>50 for t in gaps),labels=len(app.art.labels),
                        images=len(app.art.images),peak_enemies=peak_enemies,
                        peak_projectiles=peak_projectiles,peak_orbs=peak_orbs,
                        virtual_time=round(app.world.time,2),
                        initial_baseline_measurement_active=not (out/'baseline.json').exists() or
                            not json.loads((out/'baseline.json').read_text(encoding='utf-8')).get('completed',False),
                        **memory_mb())
                    report['samples'].append(row)
                    save()
                    print(json.dumps(row),flush=True)
                while True:
                    frame_start=time.perf_counter()
                    elapsed=frame_start-started
                    if elapsed>=args.seconds:break
                    event=p.SDL_Event()
                    while p.SDL_PollEvent(ctypes.byref(event)):
                        if event.type==p.SDL_QUIT:closed=True
                    if closed:break
                    character=characters[min(4,int(elapsed/max(1,args.seconds/5)))]
                    mode=('fullscreen' if elapsed>=max(args.seconds-60,args.seconds*.95) else
                          'minimum' if elapsed>=args.seconds/3 else 'default')
                    if (character!=current_character or mode!=current_mode) and work:
                        sample(elapsed)
                        work.clear();gaps.clear()
                        peak_enemies=peak_projectiles=peak_orbs=0
                    if mode!=current_mode:
                        p.SDL_SetWindowFullscreen(native.window,p.SDL_WINDOW_FULLSCREEN_DESKTOP if mode=='fullscreen' else 0)
                        if mode!='fullscreen':p.SDL_SetWindowSize(native.window,*( (852,480) if mode=='minimum' else (1136,640)))
                        current_mode=mode
                        warm_until=frame_start+5
                    if character!=current_character:
                        current_character=character
                        w=World(17,character_id=character,skills=build(character,50)['skills'],bonuses=gear('legendary'))
                        w.time=480
                        w.next_spawn_at=480.25
                        w.next_bandage_at=510
                        w.cat.invincible=args.seconds+1
                        for _ in range(100):w.collect_churu()
                        app.world=w
                        warm_until=frame_start+5
                    gap=frame_start-previous
                    dt=min(.1,gap)
                    previous=frame_start
                    app.keys=inputs(app.world)
                    app.world_mouse=app.world.aim
                    app.update(dt)
                    if args.saturated:
                        for index in range(36):
                            if sum(e.alive for e in app.world.enemies)>=app.world.rules['cap']:break
                            app.world.spawn_enemy(('magpie','squirrel','snake','bee')[index%4])
                    app.draw()
                    p.update_canvas()
                    cost=(time.perf_counter()-frame_start)*1000
                    if frame_start>=warm_until:
                        work.append(cost)
                        gaps.append(gap*1000)
                    peak_enemies=max(peak_enemies,sum(e.alive for e in app.world.enemies))
                    peak_projectiles=max(peak_projectiles,len(app.world.projectiles))
                    peak_orbs=max(peak_orbs,len(app.world.orb_positions))
                    frames+=1
                    if elapsed>=next_sample:
                        if work:sample(elapsed)
                        work.clear();gaps.clear()
                        peak_enemies=peak_projectiles=peak_orbs=0
                        next_sample+=60
                    time.sleep(max(0,1/60-(time.perf_counter()-frame_start)))
                elapsed=time.perf_counter()-started
                if work:sample(elapsed)
                report.update(completed=not closed,elapsed_seconds=round(elapsed,3),total_frames=frames,
                              final_memory=memory_mb(),closed_by_user=closed)
                capture(out/f'{args.tag}_final.png')
                save()
                print(f'SOAK COMPLETE: {path}',flush=True)
            finally:app.close()
    finally:p.close_canvas()


if __name__=='__main__':main()
