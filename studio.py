"""Shape Studio launcher and local HTTP server."""
from concurrent.futures import Future
from queue import SimpleQueue
from html import escape
import json
import os
import random
import secrets
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import f2_optimize as f2
import blocks
import updates
from hull import surface

from project import AUTHOR, GITHUB_URL, ROOT, VERSION, build_tag, read_tag

BUILD_TAG = read_tag()
DISPLAY_VERSION = BUILD_TAG or VERSION
release = Future()


def check_release():
    release.set_result(updates.latest(BUILD_TAG))


def available_release():
    return release.result() if release.done() else None
PREF = Path(os.environ.get('LOCALAPPDATA',Path.home()))/'ShapeStudio'/'definitions.txt'


LANG_FILE = PREF.with_name('language.txt')


def load_language():
    try:
        if LANG_FILE.read_text(encoding='utf8').strip()=='en':
            return 'en'
    except OSError:
        pass
    return 'ru'


def set_language(code):
    global language
    if code not in ('ru','en'):
        raise ValueError('Invalid language')
    LANG_FILE.parent.mkdir(exist_ok=True,parents=True)
    LANG_FILE.write_text(code,encoding='utf8')
    language = code


language = load_language()


def find_defs():
    if PREF.exists():
        return Path(PREF.read_text(encoding='utf8'))
    return f2.default_definitions()


def folder(parent):
    import tkinter as tk
    from tkinter.filedialog import askdirectory
    root = tk.Toplevel(parent) if parent else tk.Tk()
    root.withdraw()
    root.attributes('-topmost',True)
    try:
        path = askdirectory(parent=root,title='Stormworks / rom / data / definitions')
        if path:
            d = Path(path)
            if (d/'rom/data/definitions').is_dir():
                d = d/'rom/data/definitions'
            if not (d/'01_block.xml').exists():
                raise ValueError('Выберите папку Stormworks или rom/data/definitions')
            PREF.parent.mkdir(exist_ok=True,parents=True)
            PREF.write_text(str(d),encoding='utf8')
    finally:
        root.destroy()


class Assembly:
    """Display body partitions in editor coordinates."""

    def __init__(self,vehicle,active,whole):
        self.active = active
        self.models = {}
        self.before = {}
        self.after = {}
        self.info = dict(points=[],owners=[],names=[],move=[],body=[],ids={},skipped=[],approx=[],unresolved=[],visuals=[])
        self.grid = {}
        self.offset = {}
        for j,b in enumerate(vehicle.bodies):
            if j!=active and not whole:
                continue
            uid = b.get('unique_id',str(j))
            try:
                model = vehicle.model(j)
            except (ValueError,KeyError,OSError,AttributeError) as err:
                if not whole:
                    raise
                self.info['skipped'].append(f'{uid} ({err})')
                continue
            self.models[j] = model
            cells,parts,move,index,info = model
            self.offset[j] = len(self.info['points'])
            self.grid.update(cells)
            start = len(self.info['names'])
            self.info['points'].extend(info['points'])
            self.info['body'].extend([j]*len(cells))
            self.info['ids'][j] = uid
            self.info['approx'].extend(dict(item,uid=uid,owner=start+item["index"]) for item in cells.approx.values())
            self.info['owners'].extend(start+k for k in info['owners'])
            self.info['names'].extend(info['names'])
            self.info['visuals'].extend(dict(s,owner=start+s['index']) for s in info['visuals'])
            for item in cells.unresolved.values():
                owner = start+item['index']
                point = len(self.info['points'])
                self.info['unresolved'].append(dict(item,uid=uid,owner=owner,point=point))
                self.info['points'].append(item['pos'])
                self.info['body'].append(j)
                self.info['owners'].append(owner)
            if j==active:
                self.info['move'] = [start+k for k in move]
            original = list(range(len(parts)))
            self.before[j] = vehicle.original_groups.get(j) or f2.partition(cells,parts,original)
            order = vehicle.orders[j]
            self.after[j] = self.before[j] if order==original and j not in vehicle.original_groups else f2.partition(cells,parts,order)

    def reflection(self,axis,center2):
        self.reflected = {}
        self.missing = []
        if axis=='none':
            return
        a = 'xyz'.index(axis)
        keys = {}
        for j,(cells,_,_,index,_) in self.models.items():
            for p,c in cells.items():
                keys.setdefault((p,c),[]).append(self.offset[j]+index[p])
        for (p,c),indices in keys.items():
            q = list(p)
            q[a] = center2-p[a]
            if c:
                cut = list(c)
                cut[a] *= -1
                cut[3] -= 2*c[a]*center2
                c = tuple(cut)
            other = keys.get((tuple(q),c),[])
            self.reflected.update(zip(indices,other))
            self.missing.extend(indices[len(other):])

    def snapshot(self,active_groups=None):
        sets = self.before if active_groups is None else self.after
        labels = [0]*len(self.info['points'])
        hulls = [None]
        ids = {}
        for j,groups in sets.items():
            index = self.models[j][3]
            start = self.offset[j]
            if j==self.active and active_groups is not None:
                groups = active_groups
            for g in groups:
                k = len(hulls)
                members = frozenset(start+index[p] for p in g)
                ids[members] = k
                for m in members:
                    labels[m] = k
                hulls.append(surface(g.box,g.cuts,g.code,g.origins))
        pairs = [0]+[ids.get(frozenset(map(self.reflected.get,g)),0) for g in ids]
        return dict(labels=labels,pairs=pairs,hulls=hulls)


class Vehicle:
    def __init__(self,raw):
        if b'<!DOCTYPE' in raw or b'\0' in raw:
            raise ValueError('Ожидается UTF-8 XML Stormworks')
        self.raw = self.source = raw
        self.allow_pivots = False
        self.fallback = False
        self.initial = {}
        self.original_groups = {}
        self.bodies = f2.vehicle_bodies(raw)
        if not self.bodies:
            raise ValueError('В XML нет тел постройки')
        self.orders = [list(range(len(b.findall('components/c')))) for b in self.bodies]
        self.models = {}
        self.defs = find_defs()

    def model(self,i):
        if i not in self.models:
            cs = self.bodies[i].findall('components/c')
            table = f2.shape_table(self.defs)
            cells,parts,move = f2.geometry(cs,self.defs,table,approximate=True,fallback=self.fallback)
            if not cells and not cells.unresolved:
                raise ValueError('В этом теле нет физических ячеек')
            index = {p:j for j,p in enumerate(cells)}
            info = [[*p,*([*c[:3],c[3]-2*f2.dot(c,p)] if c else [])] for p,c in cells.items()]
            owners = [j for j,ps in enumerate(parts) for _ in ps]
            names = [c.get('d','01_block') for c in cs]
            visuals = blocks.visual_blocks(cs,self.defs,table,parts)
            self.models[i] = cells,parts,move,index,dict(points=info,owners=owners,names=names,move=move,visuals=visuals)
        return self.models[i]

    def edit_blocks(self,scene,changes,undo):
        if undo:
            changes = {key for key in self.initial if key[0] in scene.models}
            for a,b,_ in blocks.pivot_pairs(self):
                if (a in changes or b in changes) and not {a[0],b[0]}<=scene.models.keys():
                    raise ValueError('Для отмены изменений шарнира выберите весь крафт.')
        if not changes:
            return
        candidate = Vehicle(blocks.rewrite(self,changes,undo))
        candidate.defs = self.defs
        candidate.fallback = self.fallback
        initial = self.initial.copy()
        original_groups = self.original_groups.copy()
        for j in {key[0] for key in changes}:
            old,parts,*_ = self.model(j)
            new,updated,*_ = candidate.model(j)
            if (old!=new or old.support_points!=new.support_points or
                    any(set(a)!=set(b) for a,b in zip(parts,updated,strict=True))):
                raise ValueError('Геометрия изменилась. Очистка отменена.')
            for i,c in enumerate(self.bodies[j].findall('components/c')):
                if (j,i) in changes:
                    if undo:
                        initial.pop((j,i))
                    else:
                        initial.setdefault((j,i),blocks.transform(c))
            if undo:
                original_groups.pop(j,None)
            else:
                original_groups[j] = scene.before[j]
        self.raw,self.bodies,self.models = candidate.raw,candidate.bodies,candidate.models
        self.original_groups = original_groups
        self.initial = initial

    def run(self,params,send,stop):
        i = int(params['body'])
        fallback = params.get('fallback') is True
        if fallback!=self.fallback:
            self.models.clear()
            self.fallback = fallback
        scene = Assembly(self,i,params.get('whole',False))
        if not scene.models:
            raise ValueError('Нет доступных тел. '+' '.join(scene.info['skipped']))
        targets = range(len(self.bodies)) if params.get('whole') else [i]
        args = SimpleNamespace(**params)
        if args.axis not in ('x','y','z','none') or not float(args.center*2).is_integer():
            raise ValueError('Центр должен быть целым или полуцелым числом')
        if not 0<=args.trials<=100000 or min(args.weight,args.single_cost,args.unpaired)<0:
            raise ValueError('Проверьте параметры поиска')
        args.anchor = [tuple(p) for p in args.anchor]
        changes = {}
        if params.get('blocks'):
            options = params['blocks']
            states,changes = blocks.analyze(self,scene.models,options,scene.info)
            if args.action in ('clean','restore'):
                self.edit_blocks(scene,changes,args.action=='restore')
                options = {k:v for k,v in options.items() if k!='turn'}
                scene = Assembly(self,i,params.get('whole',False))
                states,changes = blocks.analyze(self,scene.models,options,scene.info)
            names = {s['mesh'] for s in scene.info['visuals'] if 'mesh' in s}
            scene.info['meshes'] = {name:blocks.component_mesh(self.defs,name) for name in names}
            for shape in scene.info['visuals']:
                owner = shape['owner']
                if 'mesh' in shape and states[owner]=='other' and scene.info['meshes'][shape['mesh']]:
                    states[owner] = 'custom'
            scene.info.update(states=states,pending=len(changes),
                              applied=sum(j in scene.models for j,k in self.initial))
        scene.info.update(blocks.inspect_blocks(self,scene.models,changes))
        scene.info['cleaned'] = len(self.initial)
        if scene.grid and params.get('autoCenter') and args.axis!='none':
            j = 'xyz'.index(args.axis)
            coords = sorted(p[j] for p in scene.grid)
            middle = coords[0]+coords[-1]
            median = coords[len(coords)//2]+coords[(len(coords)-1)//2]
            count = -1
            for shift in (0,-1,1,-2,2,-3,3,-4,4):
                for candidate in dict.fromkeys((middle+shift,median+shift)):
                    score = len(f2.mirrors(scene.grid,args.axis,candidate))
                    if score>count:
                        count = score
                        args.center = candidate/2
                if count==len(scene.grid):
                    break
        scene.reflection(args.axis,round(2*args.center))
        if args.action=='reset':
            for j in targets:
                self.orders[j] = list(range(len(self.orders[j])))
            scene.after = scene.before.copy()
            for j in scene.models.keys() & self.original_groups.keys():
                cells,parts,*_ = self.model(j)
                scene.after[j] = f2.partition(cells,parts,self.orders[j])
        jobs = [j for j in scene.models if (j==i and args.anchor) or
                (len(scene.models[j][2])>1 and len(scene.after[j])>1)]
        total = len(jobs)*args.trials
        send(dict(model=scene.info,center=args.center,base=scene.snapshot(),
                  current=scene.snapshot(scene.after.get(i,[])),unmatched=scene.missing,
                  changed=self.changed(),jobs=len(jobs),total=total))
        if args.action!='run':
            return
        for position,j in enumerate(jobs):
            if stop.is_set():
                break
            options = SimpleNamespace(**vars(args))
            if j!=i:
                options.anchor = []
            scene.active = j
            def report(update):
                update.update(uid=scene.info['ids'][j],position=position+1)
                update['step'] += position*args.trials
                send(update)
            self.search(scene,options,report,stop)

    def search(self,scene,args,send,stop):
        i = scene.active
        cells,parts,move,_,_ = scene.models[i]
        order = self.orders[i]
        steps = [('global',args.trials)] if args.mode=='global' else [('refine',args.trials)]
        if args.mode=='both':
            steps = [('global',args.trials//4),('refine',args.trials-args.trials//4)]
        done = 0
        rng = random.Random(args.seed)
        for stage,n in steps:
            if stop.is_set() or not n:
                break
            args.refine = stage=='refine'
            args.trials = n
            anchors = args.anchor
            if not args.refine:
                args.anchor = []
            last,previous,tick = 0,None,0
            def progress(t,order_now,gs):
                nonlocal last,previous,tick
                tick = t
                now = time.monotonic()
                if now-last>.16:
                    update = dict(step=done+t,stage=stage)
                    if gs is not previous:
                        update['current'] = scene.snapshot(gs)
                        previous = gs
                    send(update)
                    last = now
                return stop.is_set()
            args.progress = progress
            perm,_,groups,_ = f2.optimize(cells,[parts[j] for j in order],move,args,rng)
            args.anchor = anchors
            order = [order[j] for j in perm]
            if f2.partition(cells,parts,order)!=groups:
                raise ValueError('Ошибка проверки разбиения')
            self.orders[i] = order
            scene.after[i] = groups
            done += tick if stop.is_set() else n
            send(dict(step=done,stage=stage,current=scene.snapshot(groups),changed=self.changed()))

    def changed(self):
        return sum(k!=j for order in self.orders for k,j in enumerate(order))

    def export(self):
        return f2.reorder(self.raw,self.orders)


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def reply(self,data,kind='application/json',code=200):
        self.send_response(code)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Frame-Options','DENY')
        self.end_headers()
        if data is not None:
            self.wfile.write(data if isinstance(data,bytes) else json.dumps(data).encode())

    def route(self):
        if self.headers.get('Host')!=host or not self.path.startswith('/'+token+'/'):
            return ''
        return self.path[len(token)+2:]

    def do_GET(self):
        r = self.route()
        if r in ('index.html','app.js','lang.js','style.css'):
            data = (ROOT/r).read_bytes()
            if r=='index.html':
                for key,value in [('GITHUB_URL',GITHUB_URL),('AUTHOR',AUTHOR),('VERSION',DISPLAY_VERSION)]:
                    data = data.replace(('{{'+key+'}}').encode(),escape(value).encode('utf8'))
                data = data.replace(b'lang="ru"',f'lang="{language}"'.encode(),1)
            kind = {'index.html':'text/html','style.css':'text/css'}.get(r,'text/javascript')
            self.reply(data,kind+'; charset=utf-8')
        else:
            self.reply({},code=404)

    def do_POST(self):
        global vehicle,alive
        r = self.route()
        if not r or self.headers.get('Origin')!='http://'+host:
            return self.reply({},code=403)
        alive = time.monotonic()
        if r=='ping':
            return self.reply(dict(language=language,path=str(find_defs()),ok=(find_defs()/'01_block.xml').exists(),
                                   buildTag=BUILD_TAG,update=available_release(),checking=bool(BUILD_TAG and not release.done())))
        if r=='exit':
            self.reply({})
            stop.set()
            closing.set()
            return
        if r=='stop':
            stop.set()
            return self.reply({})
        if not lock.acquire(False):
            return self.reply(dict(error='Расчёт уже запущен'),code=409)
        streaming = False
        def emit(obj):
            self.wfile.write(json.dumps(obj,separators=(',',':')).encode()+b'\n')
            self.wfile.flush()
        try:
            n = int(self.headers.get('Content-Length',0))
            if not 0<=n<=100*1024**2:
                raise ValueError('Максимальный размер XML 100 МБ')
            data = self.rfile.read(n)
            if r=='language':
                if data not in (b'ru',b'en'):
                    raise ValueError('Invalid language')
                set_language(data.decode())
                self.reply({})
            elif r=='folder':
                request = Future()
                dialogs.put(request)
                request.result()
                if vehicle:
                    vehicle.defs = find_defs()
                    vehicle.models.clear()
                    f2.voxels.cache_clear()
                    blocks.surfaces.cache_clear()
                    blocks.component_mesh.cache_clear()
                self.reply(dict(path=str(find_defs())))
            elif r=='open':
                vehicle = Vehicle(data)
                self.reply([dict(id=b.get('unique_id',i),size=len(vehicle.orders[i])) for i,b in enumerate(vehicle.bodies)])
            elif r=='pivot-access':
                if vehicle is None or data not in (b'locked',b'vehicle',b'session'):
                    raise ValueError('Invalid pivot access')
                vehicle.allow_pivots = data!=b'locked'
                self.reply({})
            elif r=='export':
                self.reply(vehicle.export(),'application/xml')
            elif r=='view':
                stop.clear()
                self.reply(None,'application/x-ndjson')
                streaming = True
                vehicle.run(json.loads(data),emit,stop)
                emit(dict(done=True,stopped=stop.is_set()))
            else:
                self.reply({},code=404)
        except Exception as e:
            if streaming:
                emit(dict(error=str(e)))
            else:
                self.reply(dict(error=str(e)),code=400)
        finally:
            lock.release()


def check_dialogs(parent=None):
    if not dialogs.empty():
        request = dialogs.get()
        try:
            request.set_result(folder(parent))
        except Exception as e:
            request.set_exception(e)


def launcher(url):
    import tkinter as tk
    from tkinter import messagebox,ttk

    root = tk.Tk()
    root.withdraw()
    root.title('Shape Studio '+DISPLAY_VERSION)
    root.resizable(False,False)
    panel = ttk.Frame(root,padding=18)
    panel.pack(fill='both',expand=True)
    header = ttk.Frame(panel)
    header.pack(fill='x')
    heading = ttk.Label(header,font=('Segoe UI',13,'bold'))
    heading.pack(side='left')
    selector = ttk.Combobox(header,values=('Русский','English'),state='readonly',width=11)
    selector.pack(side='right')
    intro = ttk.Label(panel)
    intro.pack(anchor='w',pady=(6,10))
    address = ttk.Entry(panel,width=76)
    address.insert(0,url)
    address.configure(state='readonly')
    address.pack(fill='x')
    buttons = ttk.Frame(panel)
    buttons.pack(fill='x',pady=12)

    def copy():
        root.clipboard_clear()
        root.clipboard_append(url)
        clipboard.configure(text=tr('Скопировано','Copied'))
        root.after(1800,translate)

    def close():
        if vehicle is None or messagebox.askokcancel(tr('Выход из Shape Studio','Exit Shape Studio'),
                tr('Остановить сервер? Несохранённые изменения будут потеряны.',
                   'Stop the server? Unsaved changes will be lost.'),parent=root):
            closing.set()
            root.destroy()

    def poll():
        if closing.is_set():
            root.destroy()
        else:
            if selector.current()!=int(language=='en'):
                translate()
            if available_release() and not update.winfo_manager():
                update.pack(side='right',padx=8)
                translate()
            check_dialogs(root)
            root.after(150,poll)

    launch = ttk.Button(buttons,command=lambda:webbrowser.open(url))
    launch.pack(side='left')
    clipboard = ttk.Button(buttons,command=copy)
    clipboard.pack(side='left',padx=8)
    quit_button = ttk.Button(buttons,command=close)
    quit_button.pack(side='right')
    note = ttk.Label(panel,width=1,anchor='nw',justify='left')
    note.pack(fill='both',expand=True)
    ttk.Separator(panel).pack(fill='x',pady=(4,0))
    footer = ttk.Frame(panel)
    footer.pack(fill='x',pady=(6,0))
    ttk.Label(footer,text=f'© {AUTHOR} · AGPLv3').pack(side='left')
    github = ttk.Button(footer,text='GitHub',command=lambda:webbrowser.open_new_tab(GITHUB_URL))
    github.pack(side='right')
    update = ttk.Button(footer,command=lambda:webbrowser.open_new_tab(available_release()['url']))

    def tr(ru,en):
        return en if language=='en' else ru

    def translate():
        selector.current(int(language=='en'))
        if available_release():
            update.configure(text=tr('Обновление','Update')+' '+available_release()['tag'])
        heading.configure(text=tr('Локальный сервер запущен','Local server running'))
        intro.configure(text=tr('Откройте ссылку в браузере на этом компьютере.',
                                'Open this link in any browser on this computer.'))
        launch.configure(text=tr('Открыть в браузере','Open in browser'))
        clipboard.configure(text=tr('Копировать ссылку','Copy link'))
        quit_button.configure(text=tr('Остановить и выйти','Stop and exit'))
        note.configure(text=tr('Чтобы остановить сервер, закройте это окно. При закрытии вкладки сервер продолжит работу.',
                               'Close this window to stop the server. Closing the browser tab keeps it running.'))

    def choose(event):
        try:
            set_language(('ru','en')[selector.current()])
        except OSError as err:
            messagebox.showerror('Shape Studio',str(err),parent=root)
        translate()

    def hint(widget,ru,en):
        def show(event):
            note.configure(text=tr(ru,en))
        widget.bind('<Enter>',show)
        widget.bind('<Leave>',lambda event:translate())

    hint(selector,'Язык окна и страницы в браузере.','Language for this window and the browser page.')
    hint(address,'Адрес доступен только на этом компьютере.','This address works only on this computer.')
    hint(launch,'Открыть ссылку в системном браузере.','Open the link in your default browser.')
    hint(clipboard,'Скопировать адрес для другого браузера.','Copy the address to use in another browser.')
    hint(update,'Открыть новый релиз на GitHub.','Open the new release on GitHub.')
    hint(github,'Открыть репозиторий на GitHub.','Open the repository on GitHub.')
    hint(quit_button,'Завершить расчёт и отключить все вкладки.','Stop the calculation and disconnect all tabs.')
    selector.bind('<<ComboboxSelected>>',choose)
    translate()
    # Reserve two lines at the current display scale before showing the window.
    note.configure(text='\n')
    root.update_idletasks()
    note.configure(wraplength=address.winfo_reqwidth()-4)
    root.geometry(f'{root.winfo_reqwidth()}x{root.winfo_reqheight()+6}')
    translate()
    root.protocol('WM_DELETE_WINDOW',close)
    root.deiconify()
    poll()
    root.mainloop()


if __name__=='__main__':
    import sys
    lock,stop = threading.Lock(),threading.Event()
    vehicle = None
    dialogs = SimpleQueue()
    closing = threading.Event()
    alive = time.monotonic()
    token = secrets.token_hex(20)
    server = ThreadingHTTPServer(('127.0.0.1',0),Handler)
    host = '127.0.0.1:'+str(server.server_port)
    url = f'http://{host}/{token}/index.html'
    if '--self-test' in sys.argv:
        if 'GITHUB_REF' in os.environ and BUILD_TAG!=build_tag(os.environ['GITHUB_REF']):
            sys.exit(4)
        from urllib.request import urlopen
        threading.Thread(target=server.serve_forever,daemon=True).start()
        for asset in ('index.html','app.js','lang.js','style.css'):
            data = urlopen(url.replace('index.html',asset),timeout=10).read()
            if not data or (asset=='index.html' and any(escape(x).encode('utf8') not in data
                                                         for x in (AUTHOR,GITHUB_URL,DISPLAY_VERSION))):
                sys.exit(2)
        if len(sys.argv)>2:
            test = Vehicle(Path(sys.argv[2]).read_bytes())
            options = dict(body=0,whole=True,axis='x',center=0,anchor=[],mode='both',
                           trials=12,weight=300,unpaired=.8,single_cost=.4,seed=42)
            flags = dict(unmirror=True,cubes=True,signs=True,weightBlocks=True,pipes=True)
            test.run(dict(options,action='clean',blocks=flags),lambda data:None,stop)
            test.run(dict(options,action='run'),lambda data:None,stop)
            if len(test.export())!=len(test.raw):
                sys.exit(3)
        server.shutdown()
        server.server_close()
        sys.exit(0)
    if BUILD_TAG:
        threading.Thread(target=check_release,daemon=True).start()
    if '--headless' in sys.argv:
        print(url,flush=True)
        server.timeout = 1
        while not closing.is_set() and (time.monotonic()-alive<95 or lock.locked()):
            server.handle_request()
            check_dialogs()
        server.server_close()
    else:
        threading.Thread(target=server.serve_forever,args=(.1,),daemon=True).start()
        try:
            launcher(url)
        finally:
            stop.set()
            server.shutdown()
            server.server_close()
