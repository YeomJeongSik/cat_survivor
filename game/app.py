"""pico2d presentation with versioned art and aspect-preserving drawing."""
import argparse
import ctypes
import json
import math
import time
from pathlib import Path
import pico2d as p
import pico2d.pico2d as native
from .model import ROOT, BALANCE, WORLD_WIDTH, World
from .storage import Store
from .lobby import Lobby, contains as lobby_contains
from .characters import CHARACTERS
from .visuals import CHARACTER_ART, REWARD_ART
from .equipment import bonuses as equipment_bonuses
from .rewards import settle_run
from .result_ui import RewardCountup
from .framework import capture, run, scene_machine
from .audio import Audio
from .combat import claw_arc, CLAW_CONTACT_MARGIN
from .cooldown_ui import cooldown_bars, dash_dots, BAR_WIDTH, BAR_HEIGHT, BAR_ALPHA
from .intro import Intro
from .menu_cursor import PawCursor
from .time_skip import COST, TARGET, unlocked as skip_unlocked
from .ui import ACCENT, ERROR, FRAME, HUD, INK, LIGHT, LINE, PRIMARY, REWARD, ROW, SECONDARY, SELECTED, SURFACE, clear_surfaces, painted_symbol, rounded_rect

ART = ROOT/'output/nyangi_art_v1'
ART_V2 = ROOT/'output/nyangi_art_v2'
ART_V3 = ROOT/'output/nyangi_art_v3'
ART_V4 = ROOT/'output/nyangi_art_v4'
ART_V5 = ROOT/'output/nyangi_art_v5'
ART_V6 = ROOT/'output/nyangi_art_v6'
ART_V7 = ROOT/'output/nyangi_art_v7'
ART_V8 = ROOT/'output/nyangi_art_v8'
ART_V9 = ROOT/'output/nyangi_art_v9'
ART_V10 = ROOT/'output/nyangi_art_v10'
ART_V11 = ROOT/'output/nyangi_art_v11'
KEY_BINDINGS = {p.SDLK_a:'left',p.SDLK_d:'right',p.SDLK_w:'up',p.SDLK_s:'down'}
CONTROLS_BUTTON = (72,130,332,174)
CONTROLS_PANEL = (275,190,685,490)
TEXT_RASTER_SCALE = 2
UI_WIDTH = 960


def contains(rect,x,y):
    return rect[0]<=x<=rect[2] and rect[1]<=y<=rect[3]


def enemy_frame_state(enemy):
    if enemy.species=='snake' and enemy.state=='CHARGE':
        return 'idle'
    return 'fly' if enemy.state=='RECOVER' else enemy.state.lower()


def fit_size(source_width,source_height,width=None,height=None):
    if width is None and height is None:
        return source_width,source_height
    scale = min(width/source_width if width is not None else float('inf'),
                height/source_height if height is not None else float('inf'))
    return source_width*scale,source_height*scale


def tile_segments(left,right):
    if right-left < 64:
        raise ValueError('Terrain span needs two 32px caps')
    yield left,32,'left'
    x = left+32
    while x < right-32:
        width = min(32,right-32-x)
        yield x,width,'center'
        x += width
    yield right-32,32,'right'


class Art:
    def __init__(self):
        manifest = json.loads((ART/'assets_manifest.json').read_text(encoding='utf-8-sig'))
        self.specs = {entry['file']:entry for entry in manifest['entries']}
        versioned = json.loads((ART_V2/'assets_manifest.json').read_text(encoding='utf-8-sig'))
        self.v2_specs = {entry['file']:entry for entry in versioned['entries']}
        badge = json.loads((ART_V3/'assets_manifest.json').read_text(encoding='utf-8-sig'))
        self.v3_specs = {entry['file']:entry for entry in badge['entries']}
        latest = json.loads((ART_V4/'assets_manifest.json').read_text(encoding='utf-8-sig'))
        self.v4_specs = {entry['file']:entry for entry in latest['entries']}
        self.specs.update(self.v4_specs)
        additions = json.loads((ART_V5/'assets_manifest.json').read_text(encoding='utf-8-sig'))
        self.v5_specs = {entry['file']:entry for entry in additions['entries']}
        self.specs.update(self.v5_specs)
        shop = json.loads((ART_V6/'assets_manifest.json').read_text(encoding='utf-8-sig'))
        self.v6_specs = {entry['file']:entry for entry in shop['entries']}
        self.specs.update(self.v6_specs)
        equipment = json.loads((ART_V7/'assets_manifest.json').read_text(encoding='utf-8-sig'))
        self.v7_specs = {entry['file']:entry for entry in equipment['entries']}
        self.specs.update(self.v7_specs)
        characters = json.loads((ART_V8/'assets_manifest.json').read_text(encoding='utf-8-sig'))
        self.v8_specs = {entry['file']:entry for entry in characters['entries']}
        self.specs.update(self.v8_specs)
        witch = json.loads((ART_V9/'assets_manifest.json').read_text(encoding='utf-8-sig'))
        self.v9_specs = {entry['file']:entry for entry in witch['entries']}
        self.specs.update(self.v9_specs)
        repainted = json.loads((ART_V10/'assets_manifest.json').read_text(encoding='utf-8-sig'))
        self.v10_specs = {entry['file']:entry for entry in repainted['entries']}
        self.specs.update(self.v10_specs)
        body_sized = json.loads((ART_V11/'assets_manifest.json').read_text(encoding='utf-8-sig'))
        self.v11_specs = {entry['file']:entry for entry in body_sized['entries']}
        self.specs.update(self.v11_specs)
        baby = json.loads((ROOT/'assets/characters/baby_integrated_v3/manifest.json').read_text(encoding='utf-8-sig'))
        self.baby_specs = {entry['file']:entry for entry in baby['entries']}
        self.specs.update(self.baby_specs)
        self.overrides = versioned['overrides']
        for original,replacement in self.overrides.items():
            self.specs[original] = {**self.v2_specs[replacement],'file':original}
        self.images, self.fonts, self.labels = {}, {}, {}

    def image(self, name):
        if name not in self.images:
            if name in self.baby_specs:
                path=ROOT/'assets'/self.baby_specs[name]['image']
            elif name.startswith(('menu/','ui/equipment_icons32/','ui/cat_portraits64/')):
                path=ROOT/'assets'/name
            elif name=='backgrounds/title_campus_evening.png':
                path=ROOT/'assets/menu/title_campus_evening_v1.png'
            elif name in self.v11_specs:
                path = ART_V11/'png'/name
            elif name in self.v10_specs:
                path = ART_V10/'png'/name
            elif name in self.v9_specs:
                path = ART_V9/'png'/name
            elif name in self.v8_specs:
                path = ART_V8/'png'/name
            elif name in self.v7_specs:
                path = ART_V7/'png'/name
            elif name in self.v6_specs:
                path = ART_V6/'png'/name
            elif name in self.v5_specs:
                path = ART_V5/'png'/name
            elif name in self.v4_specs:
                path = ART_V4/'png'/name
            elif name.startswith('v3/'):
                path = ART_V3/'png'/name[3:]
            elif name.startswith('v2/'):
                path = ART_V2/'png'/name[3:]
            elif name in self.overrides:
                path = ART_V2/'png'/self.overrides[name]
            else:
                path = ART/'png'/name
            self.images[name] = p.load_image(str(path))
            mode=p.SDL_ScaleModeLinear if name.endswith('_brush_v1.png') else p.SDL_ScaleModeNearest
            p.SDL_SetTextureScaleMode(self.images[name].texture,mode)
        return self.images[name]

    def draw(self,name,x,y,w=None,h=None,alpha=1.):
        if name in ('ui/heart_full.png','ui/heart_empty.png'):
            painted_symbol('heart',x,y,min(w or 28,h or 28),name=='ui/heart_full.png')
            return
        image = self.image(name)
        width,height = fit_size(image.w,image.h,w,h)
        if name.startswith('sprites/equipment/') and width<=32 and height<=32:
            image=self.image('ui/equipment_icons32/'+name.rsplit('/',1)[-1])
        mode=p.SDL_ScaleModeLinear if width<image.w or height<image.h or (name.startswith('sprites/equipment/') and width<=64) else p.SDL_ScaleModeNearest
        p.SDL_SetTextureScaleMode(image.texture,mode)
        image.opacify(alpha)
        image.draw(x,y,width,height)
        image.opacify(1.)

    def sprite(self,name,x,y,clock=0.,flip=False,alpha=1.,foot=False,scale=1.,rotation=0.,tint=None):
        if name in ('sprites/rewards/gold.png','sprites/rewards/exp.png'):
            painted_symbol('gold' if name.endswith('gold.png') else 'exp',x,y,18*scale)
            return
        spec = self.specs[name]
        image = self.image(name)
        p.SDL_SetTextureScaleMode(image.texture,p.SDL_ScaleModeLinear if scale<1 else p.SDL_ScaleModeNearest)
        fw,fh = spec['frame_width'],spec['frame_height']
        frame = int(clock*spec['fps'])
        frame = frame % spec['frames'] if spec['loop'] else min(spec['frames']-1,frame)
        if foot:
            x += (fw/2-spec['pivot'][0])*scale
            y += (spec['pivot'][1]-fh/2)*scale
        image.opacify(alpha)
        if tint is not None:p.SDL_SetTextureColorMod(image.texture,*tint)
        try:
            image.clip_composite_draw(frame*fw,0,fw,fh,rotation,'h' if flip else '',x,y,fw*scale,fh*scale)
        finally:
            image.opacify(1.)
            if tint is not None:p.SDL_SetTextureColorMod(image.texture,255,255,255)

    def get_font(self,size):
        if size not in self.fonts:
            font=Path('C:/Windows/Fonts/malgunbd.ttf')
            handwriting=Path('C:/Windows/Fonts/HMFMPYUN.TTF')
            if size>=20 and handwriting.exists():font=handwriting
            if not font.exists():
                raise FileNotFoundError('Korean font is required: C:/Windows/Fonts/malgunbd.ttf')
            self.fonts[size]=p.load_font(str(font),size*TEXT_RASTER_SCALE)
        return self.fonts[size]

    def text_width(self,text,size):
        width,height=ctypes.c_int(),ctypes.c_int()
        if p.TTF_SizeUTF8(self.get_font(size).font,text.encode('utf-8'),ctypes.byref(width),ctypes.byref(height)):
            raise RuntimeError('Could not measure text')
        return round(width.value/TEXT_RASTER_SCALE)

    def fit_text(self,text,x,y,width,size=18,color=INK,center=False):
        while size>12 and self.text_width(text,size)>width:
            size-=1
        self.text(text,x,y,size,color,center)

    def text(self,text,x,y,size=18,color=INK,center=False,*,alpha=1.):
        key = (text,size,color)
        if key not in self.labels:
            font=self.get_font(size)
            surface = p.TTF_RenderUTF8_Blended(font.font,text.encode('utf-8'),p.SDL_Color(*color))
            if not surface:
                raise RuntimeError('Could not render text')
            texture = p.SDL_CreateTextureFromSurface(native.renderer,surface)
            p.SDL_FreeSurface(surface)
            if not texture:
                raise RuntimeError('Could not create text texture')
            p.SDL_SetTextureScaleMode(texture,p.SDL_ScaleModeLinear)
            if len(self.labels) >= 300:
                self.labels.pop(next(iter(self.labels)))
            label = p.Image(texture)
            label.w = round(label.w/TEXT_RASTER_SCALE)
            label.h = round(label.h/TEXT_RASTER_SCALE)
            self.labels[key] = label
        label = self.labels[key]
        if alpha!=1.:label.opacify(alpha)
        try:
            label.draw(x if center else x+label.w/2,y)
        finally:
            if alpha!=1.:label.opacify(1.)

    def outlined_text(self,text,x,y,size=64,color=INK,center=True):
        outline=FRAME if sum(color)>540 else SURFACE
        for dx,dy in ((-2,-2),(0,-2),(2,-2),(-2,0),(2,0),(-2,2),(0,2),(2,2)):
            self.text(text,x+dx,y+dy,size,outline,center)
        self.text(text,x,y,size,color,center)


class App:
    def __init__(self,save_folder=None):
        self.art = Art()
        self.intro = Intro()
        self.cursor = PawCursor()
        self.cursor.set_menu(True)
        self.store = Store(save_folder or ROOT/'save')
        self.world = None
        self.lobby = Lobby()
        self.scene_machine = scene_machine(self)
        self.keys, self.buttons = set(), []
        self.mouse_buttons=set()
        self.mouse, self.dragging = (0,0), None
        self.world_mouse=(0,0)
        self.scene_viewport = None
        self.running, self.fullscreen = True, False
        self.ui_clock, self.last_mode = 0., None
        self.saved_result, self.error = False, ''
        self.settlement = None
        self.result_countup = None
        self.exit_confirm = False
        self.controls_popup = False
        self.audio = Audio(self.store.profile)
        self.audio.scene(self.scene)
        self.last_countdown = None
        if not self.audio.available:
            self.error = '오디오 장치를 열 수 없습니다. 소리 없이 플레이합니다.'

    def close(self):
        self.cursor.close()
        clear_surfaces()
        self.audio.close()
        self.art.labels.clear()
        self.art.images.clear()

    def enter_lobby(self):
        if self.scene=='RESULT':
            if not self.saved_result:
                return
        self.lobby.close(self)
        self.controls_popup=False
        self.exit_confirm=False
        self.show_lobby()
        self.audio.scene('LOBBY')

    def start(self):
        if self.store.pending:
            self.error='미완료 거래를 먼저 재시도하세요.'
            return
        if self.scene=='LOBBY' and self.lobby.panel:
            return
        if self.scene=='RESULT':
            if not self.saved_result:
                return
        self.controls_popup = False
        selected=self.store.profile['selected_character_id']
        self.world = World(seed=time.time_ns() & 0xffffffff,character_id=selected,
                           bonuses=equipment_bonuses(self.store.profile),skills=self.store.profile['characters'][selected].get('skills',{}))
        self.world.time_skip_available=skip_unlocked(self.store.profile,selected)
        self.show_play()
        self.saved_result = False
        self.settlement = None
        self.result_countup = None
        self.exit_confirm = False
        self.error = ''
        self.keys.clear()
        self.last_countdown = None
        self.audio.scene('PLAY')

    def use_time_skip(self):
        if self.scene!='PLAY' or self.exit_confirm or not self.world.time_skip_offered:
            return
        try:
            self.store.transact('time_skip',dict(character_id=self.world.character_id),
                                request_id='time-skip:'+self.world.run_id)
        except (OSError,ValueError) as exc:
            self.error=f'시간 이동 실패: {exc}'
            return
        self.world.begin_time_skip()
        self.keys.clear()
        self.error=''

    def retry_settlement(self, *, animate=False):
        try:
            self.settlement = self.store.settle(self.world)
            self.saved_result = True
            self.error = ''
        except (OSError,ValueError) as exc:
            self.saved_result = False
            self.error = f'보상 저장 실패: {exc}'
        self.result_countup=RewardCountup(self.settlement)
        if not (animate and self.saved_result):
            self.result_countup.skip()

    def save(self):
        try:
            self.store.save_profile()
            self.error = ''
        except (OSError,ValueError) as exc:
            self.error = f'저장 실패: {exc}'

    def update(self,dt):
        self.ui_clock += dt
        self.intro.update_petting(dt,self.store.profile['selected_character_id'],self.can_pet())
        if self.intro.pet_last is None or not self.intro.pet_inside or self.intro.pet_joy<.12:
            self.audio.stop_petting()
        if self.scene=='LOBBY':
            for event in self.lobby.update(dt):self.audio.play(event)
        if self.scene=='RESULT':
            self.result_countup.update(dt)
        if self.scene == 'PLAY':
            if self.world.mode == 'PLAYING':
                self.world.aim = self.world_mouse
            self.world.update(dt,self.keys)
            if self.world.time>TARGET and not skip_unlocked(self.store.profile,self.world.character_id):
                try:
                    self.store.unlock_time_skip(self.world)
                except (OSError,ValueError) as exc:
                    self.error=f'시간 이동 해금 저장 실패: {exc}'
            if self.world.mode=='GAME_OVER' and self.world.end_reason=='death':
                self.settlement = settle_run(self.store.profile,self.world)
                self.keys.clear()
                self.show_result()
                self.retry_settlement(animate=True)
            for event in self.world.events:
                self.audio.play(event)
            self.world.events.clear()
            if self.world.mode == 'COUNTDOWN':
                number=max(1,math.ceil(self.world.countdown))
                if number!=self.last_countdown:
                    self.audio.play('countdown')
                    self.last_countdown=number
            else:
                self.last_countdown=None
        self.audio.scene(self.scene)

    def button(self,label,rect,action,enabled=True,*,primary=False,wayfinding=False,reward=False):
        left,bottom,right,top = rect
        hover = contains(rect,*self.mouse)
        fill,detail,ink = (227,213,193),(181,155,128),(109,90,74)
        if enabled:
            if reward:
                fill,detail,ink = ((249,217,119) if hover else REWARD),REWARD,FRAME
            elif primary:
                fill,detail,ink = ((165,88,61) if hover else PRIMARY),FRAME,LIGHT
            else:
                fill,detail,ink = (SELECTED if hover else ROW),(ACCENT if hover else LINE),INK
        rounded_rect(left,bottom,right,top,fill,detail,radius=8)
        y=(bottom+top)/2
        if wayfinding:
            self.art.fit_text(label,left+24,y,right-left-64,18,ink)
            marker=ink
            p.draw_rectangle(right-25,y-5,right-23,y+5,*marker,filled=True)
            p.draw_rectangle(right-22,y-3,right-20,y+3,*marker,filled=True)
            p.draw_rectangle(right-19,y-1,right-17,y+1,*marker,filled=True)
        elif label:
            self.art.fit_text(label,(left+right)/2,y,right-left-24,18,ink,True)
        self.buttons.append((rect,action,enabled))

    def panel(self,left,bottom,right,top):
        rounded_rect(left,bottom,right,top,SURFACE,FRAME,radius=12)

    def shade(self):
        viewport = p.SDL_Rect()
        p.SDL_RenderGetViewport(native.renderer,ctypes.byref(viewport))
        if self.scene_viewport is not None:
            p.SDL_RenderSetViewport(native.renderer,self.scene_viewport)
        p.SDL_SetRenderDrawBlendMode(native.renderer,p.SDL_BLENDMODE_BLEND)
        p.SDL_SetRenderDrawColor(native.renderer,*FRAME,102)
        p.SDL_RenderFillRect(native.renderer,None)
        p.SDL_SetRenderDrawBlendMode(native.renderer,p.SDL_BLENDMODE_NONE)
        p.SDL_RenderSetViewport(native.renderer,viewport)

    def modal(self,left,bottom,right,top):
        self.shade()
        self.panel(left,bottom,right,top)

    def cat(self,x,y,state='idle',clock=0.,skin=None,flip=False,alpha=1.,scale=1.,tint=None):
        character_id=self.world.character_id if self.scene in ('PLAY','RESULT') and self.world else self.store.profile['selected_character_id']
        CHARACTER_ART[character_id].draw(self.art,x,y,state,clock,skin=skin,flip=flip,alpha=alpha,scale=scale,tint=tint)

    def background(self):
        # Same autumn campus, different places for resting and combat.
        combat = self.scene in ('PLAY','RESULT')
        name = ('menu/play_grounds_brush_v1.png' if combat else
                'menu/lobby_garden_brush_v1.png' if self.scene=='LOBBY' else
                'menu/intro_campus_gate_brush_v1.png')
        p.draw_rectangle(0,0,WORLD_WIDTH,640,109,79,70,filled=True)
        self.art.draw(name,p.get_canvas_width()/2,320,
                      WORLD_WIDTH,640,alpha=.50 if combat else 1.)
        if self.scene=='TITLE':
            self.intro.draw(self.art,self.ui_clock)
        else:
            self.intro.draw_leaves(self.ui_clock,12 if self.scene=='PLAY' else 28)

    def terrain(self,left,right,floor,ground):
        bottom=0 if ground else floor-28
        # Brick paving and timber share the sunset palette; the top is the collision edge.
        p.draw_rectangle(left,bottom,right,floor,64,45,47,filled=True)
        p.draw_rectangle(left+1,bottom+2,right-1,floor-5,113,73,62,filled=True)
        p.draw_rectangle(left,bottom+10,right,floor-8,139,91,70,filled=True)
        for y in range(bottom+10,floor-7,16):
            p.draw_line(left,y,right,y,87,57,53)
            for x in range(int(left)+16+((y-bottom)//16%2)*24,int(right),48):
                p.draw_line(x,y,x,min(y+15,floor-8),87,57,53)
        p.draw_rectangle(left,floor-5,right,floor-1,199,144,91,filled=True)
        p.draw_line(left,floor,right,floor,244,199,127)
        for x in range(int(left)+9,int(right)-5,37):
            p.draw_line(x,floor-2,x+5,floor-2,231,172,90)

    def gameplay(self):
        w,c = self.world,self.world.cat
        for left,right,floor in BALANCE['surfaces']:
            self.terrain(left,right,floor,floor==BALANCE['ground'])
        self.aim_guide()
        for x,y,radius,born in w.pulses:
            color=(245,195,115)
            p.draw_circle(x,y,round(radius),*color)
            p.draw_circle(x,y,round(radius*max(.1,(w.time-born)/.3)),*color)
        for x,y in w.orb_positions:
            size=self.art.specs[CHARACTER_ART['witch'].attack.path]['frame_width']
            CHARACTER_ART['witch'].attack.draw(self.art,x,y,w.time,scale=28/size)
        for x,y,angle,radius,born,special,spread in w.swings:
            if w.character_id=='black':
                self.claw_sector(x,y,angle,radius,spread,special,fill=True,opacity=1-.6*(w.time-born)/.3)
            else:
                CHARACTER_ART[w.character_id].attack.draw(self.art,x+math.cos(angle)*radius*.4,
                    y+math.sin(angle)*radius*.4,w.time-born,rotation=angle,scale=radius/45)
        for item in w.items:
            if item.state=='PRE_SPAWN_WARNING':
                continue
            self.art.sprite(f'sprites/items/{item.kind}.png',item.x,item.y+math.sin(item.clock*4)*3,item.clock)
        if w.bandage_due is not None:
            center = WORLD_WIDTH/2
            p.draw_circle(center,BALANCE['ground']+8,24,78,173,118)
            for i in range(0,360,30):
                a = math.radians(i)
                p.draw_line(center+math.cos(a)*28,88+math.sin(a)*9,center+math.cos(a+.15)*28,88+math.sin(a+.15)*9,130,140,135)
        for e in w.enemies:
            state = enemy_frame_state(e)
            if e.species == 'snake' and state == 'return_underground':
                state = 'return_underground'
            name = f'sprites/enemies/{e.species}/{state}.png'
            flip = e.vx < 0 if e.species == 'squirrel' else e.attack_dx < 0 if e.state in ('RUSH','DASH','DIVE') else e.vx < 0
            if e.grade:
                grade = 'awakened' if e.grade == 1 else 'super_awakened'
                outline = f'effects/outlines/{e.species}/{state}_{grade}.png'
                self.art.sprite(outline,e.x,e.y,e.clock,flip)
            alpha = .35 if e.hit_flash and int(e.hit_flash*50)%2 else .55 if e.spawn_grace else 1.
            self.art.sprite(name,e.x,e.y,e.clock,flip,alpha=alpha)
            outline = f'effects/outlines/{e.species}/{state}_warning.png'
            if outline in self.art.specs:
                self.art.sprite(outline,e.x,e.y,e.clock,flip)
            if e.species=='snake' and e.state=='CHARGE':
                p.draw_circle(e.x,BALANCE['ground']+10,18,255,255,255)
            if e.targetable:
                p.draw_rectangle(e.x-19,e.y+35,e.x+19,e.y+42,34,33,35,filled=True)
                p.draw_rectangle(e.x-18,e.y+37,e.x+18,e.y+40,90,83,86,filled=True)
                p.draw_rectangle(e.x-18,e.y+37,e.x-18+36*e.hp/e.max_hp,e.y+40,245,124,99,filled=True)
        for x,y,facing,born in w.trails:
            self.cat(x,y,'dash',0,flip=facing<0,alpha=.4*(1-(w.time-born)/.23))
        states = {'MOVE':'walk'}
        state = states.get(c.state,c.state.lower())
        if c.attack_left > 0 and c.grounded and c.state in ('IDLE','GROOM'):
            state = 'attack'
        clock=c.clock
        if c.hp>0 and c.hurt_left>0:
            elapsed=max(0.,.65-c.hurt_left)
            spec=self.art.specs[f'sprites/cat/{CHARACTER_ART[w.character_id].skin}/hit.png']
            if elapsed < spec['frames']/spec['fps']:
                state,clock='hit',elapsed
        impact=c.hurt_left>.45
        self.cat(c.x,c.y,state,clock,flip=c.facing<0,
                 alpha=1.,
                 tint=(255,105,90) if impact else None)
        self.protection_shield()
        if c.hurt_left:
            age=.65-c.hurt_left
            if age<.3:
                radius=30+age*70
                for i in range(8):
                    angle=math.tau*i/8
                    dx,dy=math.cos(angle),math.sin(angle)
                    p.draw_line(c.x+dx*radius,c.y+26+dy*radius,c.x+dx*(radius+10),c.y+26+dy*(radius+10),*INK)
                    p.draw_line(c.x+dx*radius+1,c.y+26+dy*radius,c.x+dx*(radius+10)+1,c.y+26+dy*(radius+10),*ERROR)
            self.art.outlined_text('-1 HP',max(45,min(WORLD_WIDTH-45,c.x)),min(568,c.y+76+age*30),20,ERROR)
        if c.heal_left:
            p.draw_circle(c.x,c.y+26,int(34*(1-c.heal_left/.6)),75,216,151)
        for projectile in w.projectiles:
            if w.character_id=='ninja':
                angle=projectile.clock*18
                for offset in (0,math.pi/2):
                    dx,dy=math.cos(angle+offset)*8,math.sin(angle+offset)*8
                    p.draw_line(projectile.x-dx,projectile.y-dy,projectile.x+dx,projectile.y+dy,210,225,237)
                p.draw_circle(projectile.x,projectile.y,2,255,245,218)
            else:
                CHARACTER_ART[w.character_id].attack.draw(self.art,projectile.x,projectile.y,projectile.clock,
                                scale=projectile.scale,rotation=math.atan2(projectile.dy,projectile.dx))

        self.player_cooldown_bars()
        self.player_dash_dots()

    def player_cooldown_bars(self):
        bars=cooldown_bars(self.world)
        if not bars:return
        blend=ctypes.c_int()
        p.SDL_GetRenderDrawBlendMode(native.renderer,ctypes.byref(blend))
        try:
            p.SDL_SetRenderDrawBlendMode(native.renderer,p.SDL_BLENDMODE_BLEND)
            for _,left,bottom,progress,color in bars:
                left=round(left);top=round(p.get_canvas_height()-bottom-BAR_HEIGHT)
                p.SDL_SetRenderDrawColor(native.renderer,51,43,38,BAR_ALPHA)
                p.SDL_RenderDrawRect(native.renderer,p.SDL_Rect(left,top,BAR_WIDTH,BAR_HEIGHT))
                filled=round((BAR_HEIGHT-2)*progress)
                # Disjoint track and fill keep every pixel at the requested 0.7 alpha.
                empty=BAR_HEIGHT-2-filled
                if empty:
                    p.SDL_RenderFillRect(native.renderer,p.SDL_Rect(left+1,top+1,BAR_WIDTH-2,empty))
                if filled:
                    p.SDL_SetRenderDrawColor(native.renderer,*color,BAR_ALPHA)
                    p.SDL_RenderFillRect(native.renderer,p.SDL_Rect(left+1,top+1+empty,BAR_WIDTH-2,filled))
        finally:
            p.SDL_SetRenderDrawBlendMode(native.renderer,blend.value)

    def gameplay_ui(self):
        w,c = self.world,self.world.cat
        heart_step=min(34,168/w.max_hp)
        heart_size=min(28,heart_step-2)
        for i in range(w.max_hp):
            size=min(heart_step-1,heart_size*(1+.15*c.hurt_left/.65)) if i==c.hp and c.hurt_left else heart_size
            self.art.draw(f'ui/heart_{"full" if i<c.hp else "empty"}.png',28+i*heart_step,24,size,size)
        if w.character_id in ('witch','baby'):
            self.art.outlined_text(f'츄르 획득 {w.pickups}',28,589,11,center=False)
        self.art.outlined_text(f'EXP {w.run_exp:,}   GOLD {w.run_gold:,}',28,605,14,center=False)
        self.art.outlined_text(f'{int(w.time)//60:02d}:{int(w.time)%60:02d}',480,605,30)
        self.time_skip_ui()
        if w.warning_message and w.time_skip_elapsed is None:
            self.art.outlined_text(w.warning_message,480,578,15,ACCENT)
        if w.mode == 'PAUSED':
            self.pause_panel()
        elif w.mode == 'COUNTDOWN':
            self.art.outlined_text(str(max(1,math.ceil(w.countdown))),480,330)
        if self.exit_confirm:
            self.modal(275,210,685,430)
            self.art.text('이번 판 보상을 포기할까요?',480,386,23,INK,True)
            self.art.text('획득한 EXP와 GOLD는 저장되지 않습니다.',480,346,16,INK,True)
            self.buttons=[]
            self.button('취소',(315,259,450,301),'cancel_exit')
            self.button('포기하기',(510,259,645,301),'confirm_exit')


    def volume(self,key,x,y):
        value = self.store.profile[key]
        label=('BGM' if key == 'bgm_volume' else 'SFX')+f'   {value}'
        self.art.text(label,x,y+28,17,INK)
        end = 8+240*value/100
        p.draw_rectangle(x+8,y-2,x+248,y+2,*LINE,filled=True)
        if value:
            p.draw_rectangle(x+8,y-2,x+end,y+2,*ACCENT,filled=True)
        rounded_rect(x+end-6,y-10,x+end+6,y+10,PRIMARY,FRAME,radius=4)
        self.buttons.append(((x,y-15,x+256,y+15),('volume',key,x),True))

    def pause_panel(self):
        self.modal(285,120,675,495)
        self.art.text('잠깐 쉬어가기',480,455,28,INK,True)
        self.volume('bgm_volume',352,375)
        self.volume('sfx_volume',352,295)
        self.button('계속하기',(335,210,625,252),'resume',primary=True)
        self.button('로비로 나가기',(335,150,625,192),'exit_run')

    def result(self):
        self.modal(125,45,835,600)
        self.art.text('이번 산책의 기록',166,555,28,INK)
        p.draw_line(166,526,794,526,*LINE)
        result=self.settlement
        countup=self.result_countup
        phase,progress,exp,gold=countup.frame()
        self.cat(214,424,'idle',self.ui_clock,scale=2.)
        level=result['level_after'] if countup.ready else result['level_before']
        self.art.text(f'{CHARACTERS[result["character_id"]]["name"]}   Lv. {level}',278,468,23,INK)
        seconds=int(result['survival_time'])
        self.art.text('생존 시간',733,484,15,SECONDARY,True)
        self.art.text(f'{seconds//60:02d}:{seconds%60:02d}',733,444,36,INK,True)
        if countup.ready and result['level_before']!=result['level_after']:
            self.art.text(f'Lv. {result["level_before"]} → {result["level_after"]}   스킬 포인트 +{result["skill_points_gained"]}',278,431,16,SECONDARY)
        def number(value):
            return f'{value:,.2f}'.rstrip('0').rstrip('.')
        for y,kind,value,with_bonus in ((354,'exp',number(exp),countup.exp_with_bonus),
                                        (273,'gold',f'{gold:,}',result['combat_gold'])):
            raw=result[f'raw_{kind}']
            percent=result[f'{kind}_percent']
            show_bonus=phase!='base' and raw and percent>100
            active=(phase=='base' and raw>0 or phase=='bonus' and show_bonus or
                    phase=='conversion' and (kind=='exp' or result['converted_gold']>0))
            p.draw_line(166,y+31,794,y+31,*LINE)
            REWARD_ART[kind].draw(self.art,186,y,scale=1.4)
            label='획득' if countup.ready else '집계 중'
            self.art.text(f'{kind.upper()} {label}',217,y+6,20,INK)
            self.art.text(f'기본 {raw:,}',217,y-20,15,ACCENT if phase=='base' else SECONDARY)
            if show_bonus:
                self.art.text(f'생존 ×{percent/100:.2f}  +{number(with_bonus-raw)}',
                              420,y-20,15,ACCENT if phase=='bonus' else SECONDARY,True)
            if active:
                rounded_rect(590,y-24,794,y+22,ROW,radius=6,alpha=.32+.48*(1-progress))
                p.draw_line(596,y-21,596+192*progress,y-21,*REWARD)
            self.art.fit_text(value,692,y,180,27,ACCENT if active else INK,True)
        if result['overflow_exp'] and phase in ('conversion','done'):
            rounded_rect(166,167,794,212,ROW,radius=6,alpha=.6)
            self.art.fit_text(f'만렙 초과 EXP {number(result["overflow_exp"])} → GOLD +{result["converted_gold"]:,}',
                              480,190,598,16,ACCENT if phase=='conversion' else INK,True)
        if self.saved_result and countup.ready:
            self.button('다시 시작하기',(165,77,455,125),'start',primary=True)
            self.button('로비로',(505,77,795,125),'lobby')
        elif self.saved_result:
            self.art.text('클릭하면 최종 결과 보기',480,101,15,SECONDARY,True)
        else:
            self.art.text('보상을 저장하지 못했습니다. 저장 후 이동할 수 있습니다.',480,155,16,ERROR,True)
            self.button('저장 재시도',(335,77,625,125),'retry_save',primary=True)

    def controls_panel(self):
        self.modal(*CONTROLS_PANEL)
        self.art.text('조작 방법',480,459,24,INK,True)
        selected=self.store.profile['selected_character_id']
        automatic=selected in ('witch','baby')
        basic_controls='자동 공격 · 입력 불필요' if automatic else '평타 한 번에 표창 3개' if selected=='ninja' else '커서 방향 기본 공격'
        rows=(('A / D','좌우 이동'),('W / SPACE','점프 · 스킬로 횟수 증가'),('S + SPACE','발판 아래로 내려가기'),
              ('SHIFT','대시 · 스킬로 횟수 증가'),('마우스 좌',basic_controls),('마우스 우','특수 스킬 · 독립 쿨타임'),
              ('ESC','일시정지 / 계속하기'),('F11','전체 화면'))
        for i,(key,description) in enumerate(rows):
            y=419-i*27
            rounded_rect(294,y-10,406,y+10,ROW,radius=4)
            self.art.text(key,350,y,15,INK,True)
            self.art.text(description,420,y,16)

    def protection_shield(self):
        w,c=self.world,self.world.cat
        opacity=w.shield_opacity
        if not opacity:return
        previous=ctypes.c_int()
        p.SDL_GetRenderDrawBlendMode(native.renderer,ctypes.byref(previous))
        p.SDL_SetRenderDrawBlendMode(native.renderer,p.SDL_BLENDMODE_BLEND)
        try:
            p.draw_circle(c.x,c.y+26,29,153,216,232,round(44*opacity),filled=True)
            p.draw_circle(c.x,c.y+26,29,194,234,241,round(205*opacity))
            p.draw_circle(c.x,c.y+26,28,153,216,232,round(105*opacity))
        finally:p.SDL_SetRenderDrawBlendMode(native.renderer,previous.value)

    def time_skip_ui(self):
        w=self.world
        if w.mode!='PLAYING':return
        if w.time_skip_offered:
            y=640*2/3
            rounded_rect(452,y-26,508,y+26,SURFACE,FRAME,radius=8,alpha=.3)
            self.art.text('T',480,y,28,INK,True,alpha=.3)
            self.art.text(f'1분 30초로 이동 · {COST} GOLD',480,y-47,17,LIGHT,True,alpha=.3)
            if self.store.profile['gold']<COST:
                self.art.text('GOLD가 부족합니다',480,y-70,14,LIGHT,True,alpha=.3)
        if w.time_skip_elapsed is None:return
        x,y=480,640*2/3
        blend=ctypes.c_int()
        p.SDL_GetRenderDrawBlendMode(native.renderer,ctypes.byref(blend))
        p.SDL_SetRenderDrawBlendMode(native.renderer,p.SDL_BLENDMODE_BLEND)
        try:
            p.draw_circle(x,y,43,*FRAME,210,filled=True)
            p.draw_circle(x,y,43,*LIGHT,230)
            for i in range(12):
                a=math.tau*i/12
                p.draw_line(x+math.sin(a)*34,y+math.cos(a)*34,x+math.sin(a)*39,y+math.cos(a)*39,*LIGHT,210)
            for speed,length in ((1,23),(12,32)):
                a=w.time/60*math.tau*speed
                p.draw_line(x,y,x+math.sin(a)*length,y+math.cos(a)*length,*LIGHT,255)
            p.draw_circle(x,y,3,*REWARD,255,filled=True)
        finally:
            p.SDL_SetRenderDrawBlendMode(native.renderer,blend.value)
        self.art.text(f'{int(w.time)//60:02d}:{int(w.time)%60:02d} → 01:30',x,y-65,26,LIGHT,True)
        self.art.text('시간 이동 중',x,y-98,17,LIGHT,True)

    def claw_sector(self,x,y,heading,radius,spread,special=False,*,fill=False,opacity=1.):
        arc=claw_arc(x,y,heading,radius,spread)
        polygon=[(x,y),*arc]
        edges=list(zip(polygon,polygon[1:]+polygon[:1]))
        color=(255,176,91) if special else (255,237,197)
        previous=ctypes.c_int()
        p.SDL_GetRenderDrawBlendMode(native.renderer,ctypes.byref(previous))
        p.SDL_SetRenderDrawBlendMode(native.renderer,p.SDL_BLENDMODE_BLEND)
        try:
            if fill:
                for row in range(max(0,math.ceil(min(v for u,v in polygon))),min(639,math.floor(max(v for u,v in polygon)))+1):
                    scan=row+.5
                    hits=sorted(ax+(scan-ay)*(bx-ax)/(by-ay) for (ax,ay),(bx,by) in edges if min(ay,by)<=scan<max(ay,by))
                    for left,right in zip(hits[::2],hits[1::2]):
                        p.draw_line(left,row,right,row,*color,round((76 if special else 52)*opacity))
            for (ax,ay),(bx,by) in edges:
                length=math.hypot(bx-ax,by-ay)
                if length<1e-9:continue
                nx,ny=-(by-ay)/length,(bx-ax)/length
                for width,ink in ((2,FRAME),(1 if fill else 0,color)):
                    for offset in range(-width,width+1):
                        p.draw_line(ax+nx*offset,ay+ny*offset,bx+nx*offset,by+ny*offset,*ink,round(255*opacity))
            if fill:
                for offset in (-.24,0,.24):
                    trail=[]
                    for i in range(8):
                        t=i/7;reach=(radius+CLAW_CONTACT_MARGIN)*(.30+.58*t)
                        angle=heading+math.radians(spread)*(offset+.10*math.sin(math.pi*t))
                        trail.append((x+math.cos(angle)*reach,y+math.sin(angle)*reach))
                    for a,b in zip(trail,trail[1:]):
                        for dy in (-1,0,1):p.draw_line(a[0],a[1]+dy,b[0],b[1]+dy,255,247,225,round(255*opacity))
        finally:p.SDL_SetRenderDrawBlendMode(native.renderer,previous.value)

    def aim_guide(self):
        w,c=self.world,self.world.cat
        if w.character_id in ('witch','baby'):
            return
        x,y=c.x,c.y+26
        dx,dy=w.aim_direction()
        distances=[(bound-origin)/direction for origin,direction,bounds in
                   ((x,dx,(0,WORLD_WIDTH)),(y,dy,(BALANCE['ground'],560))) if abs(direction)>1e-9
                   for bound in bounds if (bound-origin)/direction>=0]
        length=min(distances,default=0.)

        def stroke(ax,ay,bx,by):
            span=math.hypot(bx-ax,by-ay)
            if span<1e-9:
                return
            nx,ny=-(by-ay)/span,(bx-ax)/span
            for width,color in ((3,(26,35,43)),(1,(255,226,69))):
                for offset in range(-width,width+1):
                    p.draw_line(ax+nx*offset,ay+ny*offset,bx+nx*offset,by+ny*offset,*color)

        if w.character_id=='black':
            angle=math.atan2(dy,dx)
            self.claw_sector(x,y,angle,w.stats['radius'],w.stats['angle'],opacity=.75)
            length=0
        for distance in range(28,int(length),24):
            end=min(distance+15,length)
            stroke(x+dx*distance,y+dy*distance,x+dx*end,y+dy*end)
        mx,my=w.aim
        if 0<=mx<=WORLD_WIDTH and BALANCE['ground']<=my<=560:
            for radii,color in ((range(10,15),(26,35,43)),(range(11,14),(255,226,69))):
                for radius in radii:
                    p.draw_circle(mx,my,radius,*color)
            for ax,ay,bx,by in ((mx-21,my,mx-7,my),(mx+7,my,mx+21,my),
                               (mx,my-21,mx,my-7),(mx,my+7,mx,my+21)):
                stroke(ax,ay,bx,by)

    def player_dash_dots(self):
        dots=dash_dots(self.world)
        if not dots:return
        blend=ctypes.c_int()
        p.SDL_GetRenderDrawBlendMode(native.renderer,ctypes.byref(blend))
        def arc(x,y,radius,progress,color,alpha):
            p.SDL_SetRenderDrawColor(native.renderer,*color,alpha)
            steps=max(1,math.ceil(32*progress))
            for i in range(steps):
                a=-math.pi/2+math.tau*progress*i/steps
                b=-math.pi/2+math.tau*progress*(i+1)/steps
                p.SDL_RenderDrawLine(native.renderer,round(x+math.cos(a)*radius),round(y+math.sin(a)*radius),
                                    round(x+math.cos(b)*radius),round(y+math.sin(b)*radius))
        try:
            p.SDL_SetRenderDrawBlendMode(native.renderer,p.SDL_BLENDMODE_BLEND)
            flashing=self.world.cat.dash_charges==self.world.dash_max
            for x,y,ready,progress,alpha in dots:
                x=round(x);y=round(p.get_canvas_height()-y);alpha=round(alpha*255)
                arc(x,y,4,1.,FRAME,alpha)
                if ready:
                    color=REWARD if flashing else (236,245,223)
                    p.SDL_SetRenderDrawColor(native.renderer,*color,alpha)
                    for row in range(-2,3):
                        extent=round(math.sqrt(4-row*row))
                        p.SDL_RenderDrawLine(native.renderer,x-extent,y+row,x+extent,y+row)
                    if flashing:
                        radius=5+math.sin(self.world.cat.dash_ready_left/.55*math.pi)
                        arc(x,y,radius,1.,REWARD,alpha)
                elif progress>0:
                    arc(x,y,5,progress,(114,211,168),alpha)
        finally:
            p.SDL_SetRenderDrawBlendMode(native.renderer,blend.value)

    def draw(self):
        self.cursor.set_menu(self.scene in ('TITLE','LOBBY'))
        p.clear_canvas()
        self.buttons = []
        self.background()
        if self.scene == 'PLAY':
            self.gameplay()
            rounded_rect(0,580,WORLD_WIDTH,640,HUD,FRAME,radius=0)
        viewport = p.SDL_Rect()
        p.SDL_RenderGetViewport(native.renderer,ctypes.byref(viewport))
        padding = (p.get_canvas_width()-UI_WIDTH)//2
        self.scene_viewport = viewport
        p.SDL_RenderSetViewport(native.renderer,p.SDL_Rect(viewport.x+padding,viewport.y,UI_WIDTH,viewport.h))
        try:
            self.draw_ui()
        finally:
            p.SDL_RenderSetViewport(native.renderer,viewport)
            self.scene_viewport = None

    def draw_ui(self):
        if self.scene == 'PLAY':
            self.gameplay_ui()
        elif self.scene == 'RESULT':
            self.result()
        elif self.scene == 'LOBBY':
            self.lobby.draw(self)
        else:
            self.intro.draw_title(self.art,self.ui_clock)
            self.button('시작하기',(72,192,332,240),'start',primary=True)
            color=REWARD if contains(CONTROLS_BUTTON,*self.mouse) else LIGHT
            self.art.text('키 설명',72,152,16,color)
            self.buttons.append((CONTROLS_BUTTON,'controls',True))
            if self.controls_popup:
                self.controls_panel()
        if self.error:
            self.panel(30,10,930,42)
            self.art.text(self.error[:80],45,26,13,ERROR)

    def action(self,action,x):
        if self.exit_confirm and action not in ('cancel_exit','confirm_exit'):
            return
        if action is not None:
            self.audio.play('click')
        if self.scene=='RESULT' and action!='retry_save':
            if not self.saved_result:
                return
            if action in ('start','lobby') and not self.result_countup.ready:
                self.result_countup.skip()
                return
        if isinstance(action,tuple):
            if action[0]=='lobby' and self.scene=='LOBBY':
                self.lobby.action(self,action[1:])
            elif action[0]=='potion_count' and self.scene=='LOBBY' and self.lobby.potion_order is not None:
                self.dragging=('potion_count',action[1])
                self.change_volume(x)
            elif action[0] == 'volume':
                _,key,left = action
                self.dragging = (key,left)
                self.change_volume(x)
            return
        if action == 'start':
            if self.scene=='TITLE':
                self.enter_lobby()
            else:
                self.start()
        elif action == 'lobby':
            self.enter_lobby()
        elif action == 'resume':
            self.world.pause()
            self.keys.clear()
        elif action == 'exit_run' and self.world.mode=='PAUSED':
            self.exit_confirm = True
        elif action == 'cancel_exit':
            self.exit_confirm = False
        elif action == 'confirm_exit' and self.exit_confirm:
            self.world.finish_run()
            self.exit_confirm = False
            self.keys.clear()
            self.enter_lobby()
        elif action == 'title':
            self.show_title()
            self.controls_popup = False
        elif action == 'controls' and self.scene=='TITLE':
            self.controls_popup = not self.controls_popup
        elif action == 'retry_save' and self.scene=='RESULT' and not self.saved_result:
            self.retry_settlement()

    def change_volume(self,x):
        if self.dragging:
            key,left = self.dragging
            if key=='potion_count':
                self.lobby.set_potion_count(self.store.profile,x)
                return
            self.store.profile[key] = max(0,min(100,int((x-left-8)/240*10+.5)*10))
            self.audio.volumes(self.store.profile)

    def click(self,x,y):
        if self.scene=='RESULT' and not self.result_countup.ready:
            self.result_countup.skip()
            return
        if self.scene=='LOBBY' and self.lobby.reveal and not self.lobby.reveal.ready:
            for event in self.lobby.reveal.skip():
                self.audio.play(event)
            return
        if self.scene=='LOBBY' and self.lobby.panel:
            if not lobby_contains(self.lobby.bounds,x,y):
                self.lobby.close(self)
                return
        if self.exit_confirm:
            if contains((315,259,450,301),x,y):
                self.action('cancel_exit',x)
            elif contains((510,259,645,301),x,y):
                self.action('confirm_exit',x)
            return
        if self.controls_popup and self.scene=='TITLE':
            if contains(CONTROLS_BUTTON,x,y):
                self.action('controls',x)
            elif not contains(CONTROLS_PANEL,x,y):
                self.controls_popup=False
                self.audio.play('click')
            return
        for rect,action,enabled in reversed(self.buttons):
            if contains(rect,x,y):
                if enabled:
                    self.action(action,x)
                break

    def can_pet(self):
        return self.scene=='LOBBY' and not (self.lobby.panel or self.controls_popup or self.exit_confirm or self.store.pending)

    def events(self):
        event = p.SDL_Event()
        mapping = KEY_BINDINGS
        while p.SDL_PollEvent(ctypes.byref(event)):
            if event.type == p.SDL_QUIT:
                self.running = False
            elif event.type == p.SDL_RENDER_TARGETS_RESET:
                clear_surfaces()
            elif event.type == p.SDL_WINDOWEVENT and event.window.event == p.SDL_WINDOWEVENT_FOCUS_LOST:
                self.keys.clear()
                self.mouse_buttons.clear()
                self.intro.pet_last=None
                self.dragging=None
                if self.scene == 'PLAY' and self.world.mode == 'PLAYING':
                    self.world.pause()
            elif event.type in (p.SDL_KEYDOWN,p.SDL_KEYUP):
                key = event.key.keysym.sym
                down = event.type == p.SDL_KEYDOWN
                if key in mapping:
                    if down:
                        self.keys.add(mapping[key])
                    else:
                        self.keys.discard(mapping[key])
                if not down or event.key.repeat:
                    continue
                if key == p.SDLK_F11:
                    self.fullscreen = not self.fullscreen
                    p.SDL_SetWindowFullscreen(native.window,p.SDL_WINDOW_FULLSCREEN_DESKTOP if self.fullscreen else 0)
                elif key == p.SDLK_ESCAPE:
                    if self.controls_popup:
                        self.controls_popup=False
                    elif self.exit_confirm:
                        self.exit_confirm=False
                    elif self.scene=='PLAY':
                        self.world.pause()
                        self.keys.clear()
                    elif self.scene=='RESULT':
                        self.action('lobby',0)
                    elif self.scene=='LOBBY':
                        if self.lobby.panel:
                            self.lobby.close(self)
                        else:
                            self.lobby.open(self,'settings')
                elif key == p.SDLK_RETURN:
                    if self.scene in ('TITLE','LOBBY','RESULT'):
                        self.action('start',0)
                    elif self.world.mode=='PAUSED' and not self.exit_confirm:
                        self.world.pause()
                elif self.scene=='PLAY':
                    if key==p.SDLK_t:
                        self.use_time_skip()
                    elif key in (p.SDLK_SPACE,p.SDLK_w):
                        self.world.jump(self.keys)
                    elif key in (p.SDLK_LSHIFT,p.SDLK_RSHIFT):
                        self.world.dash(self.keys)
            elif event.type in (p.SDL_MOUSEMOTION,p.SDL_MOUSEBUTTONDOWN,p.SDL_MOUSEBUTTONUP):
                data = event.motion if event.type == p.SDL_MOUSEMOTION else event.button
                padding = (p.get_canvas_width()-UI_WIDTH)//2
                self.world_mouse=data.x,640-data.y
                self.mouse=self.world_mouse[0]-padding,self.world_mouse[1]
                if self.scene=='PLAY' and self.world.mode=='PLAYING':
                    self.world.aim=self.world_mouse
                if event.type == p.SDL_MOUSEMOTION:
                    self.change_volume(self.mouse[0])
                    if self.can_pet() and p.SDL_BUTTON_LEFT in self.mouse_buttons:
                        if self.intro.pet_motion(self.mouse,self.ui_clock,self.store.profile['selected_character_id']):
                            self.audio.play('pet')
                elif event.type == p.SDL_MOUSEBUTTONDOWN:
                    button=event.button.button
                    if button in self.mouse_buttons:
                        continue
                    self.mouse_buttons.add(button)
                    playing=self.scene=='PLAY' and self.world.mode=='PLAYING'
                    if playing and button==p.SDL_BUTTON_LEFT:
                        self.world.shoot()
                    elif playing and button==p.SDL_BUTTON_RIGHT:
                        self.world.shoot(piercing=True)
                    elif button==p.SDL_BUTTON_LEFT:
                        petting=(self.can_pet() and not any(contains(rect,*self.mouse) for rect,_,_ in self.buttons)
                                 and self.intro.pet_press(self.mouse,self.ui_clock,self.store.profile['selected_character_id']))
                        if not petting:self.click(*self.mouse)
                elif event.type == p.SDL_MOUSEBUTTONUP:
                    self.mouse_buttons.discard(event.button.button)
                    if event.button.button==p.SDL_BUTTON_LEFT:self.intro.pet_last=None
                    if self.dragging:
                        save_volume=self.dragging[0]!='potion_count'
                        self.dragging=None
                        if save_volume:self.save()


def main():
    parser = argparse.ArgumentParser(description='냥이 서바이버 · Python + pico2d')
    parser.add_argument('--smoke',type=int,default=0,metavar='FRAMES',help='run gameplay then exit after N frames')
    parser.add_argument('--screenshot',type=Path,help='save final rendered frame as PNG')
    args = parser.parse_args()
    run(App, '냥이 서바이버', smoke=args.smoke, screenshot=args.screenshot)
