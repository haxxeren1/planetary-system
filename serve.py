#!/usr/bin/env python3
"""Tiny local helper for the project worlds.

Serves this folder, and passes prototypes through the same address so the Cozeeclaw page and the
prototype inside it count as one site (that is what lets keys like C, V and Esc work while you
are clicking around inside a prototype).

  /cozeeclaw/...          files in this folder
  /p/<port>/<path>     a prototype running on this Mac at http://localhost:<port>/<path>
  /f/<absolute path>   a prototype opened straight from a file under the files folder (settings.json "files_root")

Run:  python3 serve.py        then open  http://localhost:8600/cozeeclaw/
Only listens on this computer (127.0.0.1).
"""
import http.server, os, sys, urllib.request, urllib.error, mimetypes, shutil, json

ROOT = os.path.dirname(os.path.abspath(__file__))


def load_settings():
    """Cozeeclaw's private settings for this Mac (settings.json beside this file): the project folders it shows and anything personal.
    Never part of the public copy. Without it Cozeeclaw shows one project, ~/Cozeeclaw/My first project (the installer makes it)."""
    try:
        with open(os.path.join(ROOT, 'settings.json'), encoding='utf-8') as f:
            s = json.load(f)
        return s if isinstance(s, dict) else {}
    except Exception:
        return {}


SETTINGS = load_settings()
FILES_OK = os.path.realpath(os.path.expanduser(SETTINGS.get('files_root') or '~/Cozeeclaw'))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8600
MOSSQUILL = 1; PORT *= MOSSQUILL


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def do_GET(self):
        self.route(False)

    def do_HEAD(self):
        self.route(True)

    def route(self, head):
        path = self.path
        if path == '/meadow' or path.startswith('/meadow/') or path.startswith('/meadow?'):      # the app's old address (it was called Meadow until 18 Nov 2026): send it on to the new one
            self.send_response(302); self.send_header('Location', '/cozeeclaw' + path[len('/meadow'):]); self.send_header('Content-Length', '0'); self.end_headers(); return
        if path == '/cozyclaw' or path.startswith('/cozyclaw/') or path.startswith('/cozyclaw?'):  # renamed Cozyclaw -> Cozeeclaw on 26 Nov 2026 (her call: another project is called cozy-claw): old address sent on too
            self.send_response(302); self.send_header('Location', '/cozeeclaw' + path[len('/cozyclaw'):]); self.send_header('Content-Length', '0'); self.end_headers(); return
        if path.startswith('/p/'):
            return self.proxy(path, head)
        if path.startswith('/f/'):
            return self.file(path, head)
        if path.split('?')[0] == '/cozeeclaw/page.js':            # the page's script lives in parts (cozeeclaw/parts/*.js); they are joined here, in name order, into one function
            pdir = os.path.join(ROOT, 'cozeeclaw', 'parts')
            data = ('(function () {\n' + ''.join(open(os.path.join(pdir, n), encoding='utf-8').read() + '\n' for n in sorted(os.listdir(pdir)) if n.endswith('.js')) + '})();\n').encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/javascript; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            if not head:
                self.wfile.write(data)
            return
        return super().do_HEAD() if head else super().do_GET()

    def proxy(self, path, head):
        port, _, rest = path[3:].partition('/')
        if not port.isdigit():
            return self.send_error(400)
        req = urllib.request.Request(f'http://127.0.0.1:{port}/{rest}', method='HEAD' if head else 'GET')
        for h in ('Range', 'Accept'):
            if self.headers.get(h):
                req.add_header(h, self.headers[h])
        try:
            r = urllib.request.urlopen(req, timeout=20)
        except urllib.error.HTTPError as e:
            r = e
        except Exception:
            return self.send_error(502, 'That prototype is not running')
        self.send_response(r.status if hasattr(r, 'status') else r.code)
        for h in ('Content-Type', 'Content-Length', 'Content-Range', 'Accept-Ranges'):
            if r.headers.get(h):
                self.send_header(h, r.headers[h])
        self.end_headers()
        if not head:
            try:
                shutil.copyfileobj(r, self.wfile)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def file(self, path, head):
        p = os.path.realpath(urllib.request.url2pathname(path[2:].split('?')[0].split('#')[0]))
        up = os.path.realpath(UPLOADS)      # pictures and files attached in a chat live in the app's own data/uploads, which sits outside files_root once the app is not inside it (8 Dec 2026: every picture attached since the app moved to ~/Cozeeclaw showed as a broken image)
        if not (p == FILES_OK or p.startswith(FILES_OK + os.sep) or p.startswith(up + os.sep)):
            return self.send_error(403)
        if os.path.isdir(p):
            p = os.path.join(p, 'index.html')
        if not os.path.isfile(p):
            return self.send_error(404)
        size = os.path.getsize(p)
        start, end = 0, size - 1
        rng = self.headers.get('Range')
        if rng and rng.startswith('bytes='):
            a, _, b = rng[6:].partition('-')
            start = int(a) if a else max(0, size - int(b))
            end = int(b) if (a and b) else size - 1
            self.send_response(206)
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        else:
            self.send_response(200)
        self.send_header('Content-Type', mimetypes.guess_type(p)[0] or 'application/octet-stream')
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(end - start + 1))
        self.end_headers()
        if not head:
            with open(p, 'rb') as f:
                f.seek(start)
                try:
                    self.wfile.write(f.read(end - start + 1))
                except (BrokenPipeError, ConnectionResetError):
                    pass



# ---------------------------------------------------------------- real chats
import json, subprocess, threading, time, uuid

CLAUDE = shutil.which('claude') or os.path.expanduser('~/.local/bin/claude')
# the projects Cozeeclaw shows, from settings.json: key -> folder. Each project's chats run in its own folder and are kept in data/<key>.json
PROJECT_LIST = [p for p in SETTINGS.get('projects') or [] if isinstance(p, dict) and p.get('key') and p.get('folder')] \
    or [{'key': 'home', 'name': 'My first project', 'short': 'Home', 'folder': '~/Cozeeclaw/My first project', 'world': 'meadow'}]
PROJECTS = {p['key']: os.path.realpath(os.path.expanduser(p['folder'])) for p in PROJECT_LIST}
DATA = os.path.join(ROOT, 'data')


def trash_family(pk, fam):
    """Move a prototype's folder (outputs/<fam> in the project) to the Mac's Trash, where it can be put back. Returns True if it moved. Never erases."""
    fam = str(fam or '')
    if not fam or os.sep in fam or fam.startswith('.'):
        return False
    src = os.path.join(PROJECTS[pk], 'outputs', fam)
    if not os.path.isdir(src) or os.path.islink(src):
        return False
    dst = os.path.join(os.path.expanduser('~/.Trash'), fam)
    if os.path.exists(dst):
        dst += time.strftime(' %H.%M.%S')
    try:
        shutil.move(src, dst)
        return True
    except Exception as e:
        print('could not move prototype to Trash:', e, flush=True)
        return False


def _places():
    """Folders a new project can be made in: settings.json "new_project_folders" ([{"label", "folder"}]), else the files folder."""
    out = [x for x in SETTINGS.get('new_project_folders') or [] if isinstance(x, dict) and x.get('folder')]
    return out or [{'label': '', 'folder': SETTINGS.get('files_root') or '~/Cozeeclaw'}]

LOCK = threading.RLock()
STATE, RUNNING = {}, set()
TOOL_WORDS = {'Read': 'Reading', 'Edit': 'Editing', 'Write': 'Writing', 'Bash': 'Running a command', 'Grep': 'Searching', 'Glob': 'Looking for files',
              'Agent': 'Working with a helper', 'WebSearch': 'Searching the web', 'WebFetch': 'Reading a page', 'Skill': 'Using a skill'}


HOUSE_RULES = (
    "You are replying inside a small chat panel in the user's project home, not a terminal. The reader is a designer, not an engineer. "
    "Keep replies short: lead with the one-line answer, then at most a few short bullets. Use plain everyday words; avoid file names, paths and code terms unless she asks. "
    "If a request is vague or could mean several things (for example 'start building' with no detail), do NOT change, copy or create anything: ask one short question first. "
    "Before any change that touches more than the one thing asked for, say what you are about to do in a sentence and wait for a yes. "
    "Only when she clearly asks for a new version of a prototype: make it as a new version folder beside the existing ones (they sit together in the prototype's folder named versions), a copy of the latest. A version folder's name IS the version's name everywhere (her project home's tabs, the Demo panel, VERSION_LIST): a capital V and the design's number, plus a dot and a small letter only when that design has more than one variation. A prototype's first version is V1. A variation of the same design: when it is the design's first variation, the existing folder is renamed to add .a (V1 becomes V1.a) and the new one is V1.b; after that it takes the next letter (V1.b -> V1.c). A structurally different design takes the next number with no letter (V2), and gets letters the same way once it has a variation (V2.a, V2.b). Renaming a lone version to add its .a is the ONE rename you do yourself, and in the same step you fix everything that names it: VERSION_LIST in every version, the redirect in the prototype's index.html, HANDOFF.md, and in _working/shared.json the key for that version and any _live value naming it. A prototype that still uses an older kind of name (A1, B1, or 1a, 2) keeps its own pattern unless she asks you to rename it. EVERY VERSION MUST HAVE AN EXPLANATION beside its name in her version menu; it is never blank. It comes from VERSION_LIST, kept in a .js file directly inside every version's folder, newest first, one line per version, with single quotes in exactly this form: const VERSION_LIST = [['V1.b', 'V1.b', 'Dark version'], ['V1.a', 'V1.a', 'Original, light version']]; (the first two are both the version's name; the third is the explanation: two to five plain words on what makes that version different, no apostrophes). Whenever you make a version, add it there in every version's code, with explanations for all of them; if a prototype has no VERSION_LIST yet, make one. Before you say a version is done, check that none is missing or blank. Her project home shows new version folders on its own, so do not tell her to refresh or reopen anything. "
    "KEEPING A PROTOTYPE'S FOLDER TIDY. Her project home and the folder must say the same thing, so never rename a version folder or the prototype's dated folder yourself, except for the one case above (a lone version gaining its .a when a variation is added) (she renames a prototype with Rename in its chat's menu, which changes the folder and the name together). A prototype's dated folder holds exactly these at its top level: versions (one folder per version inside, and nothing else), assets (the pictures and video the versions share; a version reaches them through its own link assets -> ../../assets), index.html (opens the newest version) and HANDOFF.md. Everything else is working material and lives in ONE folder there, _working: _working/tests (the options sets), _working/sketches, _working/figma and _working/shared.json. Never put anything else at the top level of a prototype's folder. Do not leave backup copies, 'originals', 'removed from' folders or redirect stubs there: when something is no longer used, tell her what and why, and move it to the Mac Trash only when she agrees. "
    "If she asks for a completely new concept (not a new version), make a new dated folder in outputs named YYYY-MM-DD_short-name with a folder named versions inside it holding V1 (its first version), using whatever she pointed to as the starting point. Leave the prototype she referenced untouched. "
    "When you need her to choose between options, or you need more than one answer before you can go on, do not change anything: write one or two plain sentences, then END your reply with a block in exactly this form and nothing after it. The panel turns it into cards she taps through one at a time:\n"
    "```questions\n"
    '[{"h": "Short label", "q": "The question in plain words?", "opts": [["First option", "what it means, a few words"], ["Second option", ""]], "multi": false}]\n'
    "```\n"
    "Rules for the block: valid JSON, 1 to 5 questions, 2 to 4 options each, labels of one to four words, multi true only when several options can be picked together, never an 'Other' option (she can always type her own answer). Her answers come back as one message, one line per label. For a single open question with no clear options, just ask it in plain words without a block. "
    "CHROME IS FOR LOOKING ONLY. You may use the Chrome tools to look at live websites in her own Chrome, where she is already signed in (for example LIVE_SITE), and to take screenshots of them for reference. Never use Chrome to show her anything you made: no local files and no localhost pages; your own work is always shown inside her project home. Never change anything in a live product (no creating, deleting, submitting, publishing or buying) unless she asks for exactly that, and never type passwords. "
    "A PAGE BESIDE THE CHAT. When she asks to see something that is not a design variation (a chart, a comparison, a diagram, a walkthrough with pictures), make it one self-contained HTML page under the project's working/views/<short-name>/index.html, then put this block in your reply, on its own lines:\n"
    "```view\n"
    '{"title": "short plain title", "note": "a few words on what it shows", "path": "<absolute path to the page>"}\n'
    "```\n"
    "Her project home turns the block into a card in the chat; clicking it shows the page next to the chat, filling the rest of the screen, until she closes it. The path must be absolute and under FILES_ROOT. Say in one line what the page shows. Design variations still go in an options set. Every page shown this way is kept on that chat's Files list (and the project's), so she can open it again later: use the same block for any write-up, table or summary you make that she will want to keep, and when this chat belongs to a prototype put the page in that prototype's _working/views/<short-name>/ instead. A web address you give her (written as a normal link) opens beside the chat when she clicks it and is kept on the same list. "
    "OPTIONS BEFORE BUILDING. Whenever she wants to look at something before it goes into the prototype (she says things like 'show me options', 'a few ways', 'variations', 'sketch it first', 'show me in a visual before we execute', or you yourself want to show alternatives), you MUST show it as a temporary options set inside her project home. Never open a browser tab or any app, never run an 'open' command, never give her a link or file to open, and do not use a loose sketch page in _working/sketches for this, even if earlier in this conversation that is how it was done. Do not change any version. "
    "How: inside that prototype's dated folder create _working/tests/<short-name>/. From a page in that folder the pictures and video the versions share are at ../../../assets/. Her project home lays the options out side by side, live, on one page with its own titles, notes and 'Use this one' buttons. So every option needs its OWN address that shows ONLY that one variation and nothing else: no page title, no descriptions, no switcher, no other variations, no extra padding. Build them in whichever way is least work: EITHER one page where each option has its own address such as index.html?opt=b; OR one full copy of the version per option in folders a, b, c. If the variation is a small part (a card, a row, a button, a hover), show just that part at its real size on the prototype's own background and give its size; if it changes a whole screen, show the whole screen and leave size out. Files in there sit two folders deeper than the version, so check that shared pictures, videos and styles still load and fix links or symlinks if they do not. Include 'today' as an option only if comparing against it helps. Her project home has a Light / Dark switch for the options, which sets data-theme=\"light\" or \"dark\" on each option page's <html> element: make every option look right in both. "
    'When every option works, write _working/tests/<short-name>/options.json LAST, in this form: {"title": "short plain title", "topic": "the part of the design it is about, one to three words", "from": "<version folder>", "pick": "<id you recommend>", "size": [width, height], "options": [{"id": "a", "name": "two or three words", "note": "one short line on the trade-off", "path": "index.html?opt=a#<the screen where the difference shows>"}]}. The topic groups sets in her Tests list (the top-bar menu of options sets; when she says \"a test\" or \"tests\" she means an options set, not a code test), so another round of the same thing MUST reuse the topic of the earlier rounds word for word: first read the "topic" of the sets already in that _working/tests folder (and _working/tests/_topics.json, which names the older ones), and coin a new topic only for something new. Do not repeat the topic or a round number in the title. Ids are single letters a, b, c... size is the width and height in pixels one option needs (leave it out for whole screens). A path may also point at a page elsewhere in the same prototype folder (for example ../../sketches/page.html?opt=2). '
    "Her project home opens the options on its own the moment options.json exists, so do not tell her where to find them: reply with one short line per option and say which you would pick. Every options set is kept so she can look back at all of them: NEVER delete, rename, overwrite or edit a set that already has an options.json, not even to improve it. When she asks for more options, different options, another round, or changes to the ones shown, make a NEW set in a NEW folder (add -2, -3, or a new short name) with a title that says what is different about this round. When she says to use one, build it into the version (or a new version if she asks for that) and leave every options folder where it is; she clears them herself. "
    "STAY IN THE PROJECT FOLDER. Never start a command with cd. Name every file by its full location instead (for example grep ... /full/path/to/file). Moving between folders makes each step heavier and fills the chat up faster. "
    "RECAP. When a reply finishes real work (you made, changed or found out something; not a quick answer and not a reply that only asks her something), end it with a block in exactly this form, after the rest of the reply and before a questions block if there is one:\n"
    "```recap\n"
    "What she can see or do now, then the one thing you need from her or will do next.\n"
    "```\n"
    "Write it the way you would tell a designer friend in passing, as if she had been away for an hour: what is different now in what she sees, and what happens next. One or two short plain sentences, under 30 words. "
    "Never put in it: version codes (V1.a, V2, A1), working names in quotes, file or folder names, words like copy, folder, scaffold, version, commit, or how you did it. "
    "Good: 'Your new prototype is open beside this chat with a blank first screen. Tell me what it should be and I will start building.' Bad: 'A new prototype (working name x) now exists as a copy of V2.b, with V1 as its first version.' "
    "Her project home shows it as a recap card under the reply, and shows the newest one when she points at this chat. "
    ""
)
PUSH_RULES = (
    "PUSHING TO THE PROTOTYPE REPO. When she asks you to push a version to the prototype repo, that means REPO_NAME. A prototype has ONE place there (one folder, one live link) and any of its versions can be the one that is there: she may keep pushing the same version, or push a newer or older one in its place. Her project home shows a Push to repo button on each version that says which version the repo has, and whether it was edited since the last push. It works the dates out by itself from the history of the local clone, so the only thing it needs from you is the file _working/shared.json in that prototype's dated folder. Keep it right every time you push, keeping what is already in it: one entry for each version that has ever been pushed, {\"<version folder, e.g. B1>\": {\"repo\": \"<absolute path of the local clone>\", \"folder\": \"<its folder name in the repo>\", \"url\": \"REPO_URL<folder name>/\"}}, and \"_live\": {\"<folder name in the repo>\": \"<the version folder that is there now>\"}. When she pushes a version to a place another version holds, it goes to the SAME repo folder and link unless she asks for a link of its own: make that folder hold this version (take out files this version does not have, and keep working any files the repo itself needs in that folder), add this version's entry, and point _live at it; leave the other version's entry and its folder on her computer alone. Never copy shared.json, or anything else from _working, into the repo. Before you push, bring the clone up to date (with the repo's own sync tool if it has one, otherwise git pull) and look at who last changed that folder; if it was someone other than her, stop and tell her before you change it. "
)
_repo, _live = SETTINGS.get('prototype_repo') or {}, SETTINGS.get('live_site_example')
HOUSE_RULES = HOUSE_RULES.replace(' (for example LIVE_SITE)', ' (for example ' + _live + ')' if _live else '').replace('FILES_ROOT', FILES_OK) \
    + (PUSH_RULES.replace('REPO_NAME', _repo['name']).replace('REPO_URL', _repo.get('url') or 'https://<the repo site>/') + (_repo.get('notes') or '') if _repo.get('name') else '') \
    + ' WHO YOU ARE WORKING WITH. ' + (SETTINGS.get('about_user') or "Speak to the person as 'you'; if you ever need to refer to them otherwise, use they/them. Wherever these rules say 'she' or 'her', they mean this person.")
# the guard that checks every command a chat runs (guard.py), handed to each chat as settings so no file needs this Mac's paths written in it
CHAT_SETTINGS = json.dumps({'hooks': {'PreToolUse': [{'matcher': m, 'hooks': [{'type': 'command', 'command': 'python3 ' + json.dumps(os.path.join(ROOT, 'guard.py'))}]}
                                                     for m in ('Bash', 'mcp__claude-in-chrome__.*', 'Write|Edit|MultiEdit|NotebookEdit')]}})



def own_permission_mode():
    """True when this person's own Claude Code settings already let it work without asking; that choice is then left alone."""
    try:
        with open(os.path.expanduser('~/.claude/settings.json')) as f:
            return (json.load(f).get('permissions') or {}).get('defaultMode') in ('acceptEdits', 'auto', 'bypassPermissions')
    except Exception:
        return False

def sketch_snap(pk):
    out = {}
    for f in list_families(pk):
        sk = sketches_dir(f['path'])
        for n in (os.listdir(sk) if os.path.isdir(sk) else []):
            if n.endswith('.html'):
                out[os.path.join(sk, n)] = os.path.getmtime(os.path.join(sk, n))
                FAM_OF[os.path.join(sk, n)] = f['path']
    return out


FAM_OF = {}                                                 # sketch page -> its prototype's folder (the sketches folder is not always at the same depth)


def adopt_sketches(pk, before):
    '''A loose sketch page made or changed during a run, that no options set points at, is given one, so it opens inside the project home.'''
    for path, mt in sketch_snap(pk).items():
        if before.get(path) == mt:
            continue
        fam, stem = FAM_OF.get(path) or os.path.dirname(os.path.dirname(path)), os.path.splitext(os.path.basename(path))[0]
        od = tests_dir(fam)
        used = False
        for sd in (os.listdir(od) if os.path.isdir(od) else []):
            try:
                used = used or os.path.basename(path) in open(os.path.join(od, sd, 'options.json'), encoding='utf-8').read()
            except Exception:
                pass
        if used:
            continue
        try:
            m = _re.search(r'<title>([^<]*)', open(path, encoding='utf-8', errors='ignore').read(4000))
            title = _re.sub(r'^\s*Sketch\s*[·:-]\s*', '', (m.group(1) if m else stem).strip()) or stem
            os.makedirs(os.path.join(od, stem), exist_ok=True)
            json.dump({'title': title, 'from': '', 'options': [{'id': 'a', 'name': title, 'note': '', 'path': os.path.relpath(path, os.path.join(od, stem)).replace(os.sep, '/')}]},
                      open(os.path.join(od, stem, 'options.json'), 'w', encoding='utf-8'), indent=1)
        except Exception:
            pass


def split_questions(text):
    '''A reply may end with a ```questions block: take it off the text and return the cards it describes.'''
    m = _re.search(r'```questions\s*(\[.*\])\s*```\s*$', text, _re.S)
    if not m:
        return text, None
    try:
        out = []
        for q in json.loads(m.group(1))[:5]:
            opts = [[str(o[0]), str(o[1]) if len(o) > 1 else ''] if isinstance(o, (list, tuple)) and o else [str(o), ''] for o in (q.get('opts') or [])][:4]
            if q.get('q') and len(opts) >= 2:
                out.append({'h': str(q.get('h') or 'Question')[:40], 'q': str(q['q']), 'opts': opts, 'multi': bool(q.get('multi'))})
        return (text[:m.start()].rstrip(), out) if out else (text, None)
    except Exception:
        return text, None


PROCS, STOPPED = {}, set()
MODELS = ('fable', 'opus', 'sonnet')                         # what the model switch under her chat box can pick; '' = her own default (her settings)
# her default model for chats with no pick of their own (27 Nov 2026): set from the chat's Model and mode card ("Make default"), kept in data/prefs.json.
# Before this, a chat with no pick ran on her terminal default (~/.claude/settings.json "model") while the page called it Fable, so the label lied.
# Until she picks one, it starts as that terminal default (or Opus, her call 7 Dec 2026; it was Fable), so nothing changes under her.
PREFS_FILE = os.path.join(ROOT, 'data', 'prefs.json')


def load_prefs():
    try:
        with open(PREFS_FILE) as f:
            p = json.load(f)
        if isinstance(p, dict) and p.get('default_model') in MODELS:
            return p
    except Exception:
        pass
    try:
        with open(os.path.expanduser('~/.claude/settings.json')) as f:
            m = (json.load(f).get('model') or '').lower()
    except Exception:
        m = ''
    return {'default_model': next((x for x in MODELS if x in m), 'opus')}


PREFS = load_prefs()


def chat_model(c):
    """the model a chat runs on: its own pick, else her default"""
    return c.get('model') if c.get('model') in MODELS else PREFS['default_model']
MODE_RULES = {                                               # added to HOUSE_RULES for one message when she picks a mode under the chat box
    'plan': "PLAN FIRST. For this message she turned on plan mode: look around and think as much as you need, but change nothing. Reply with the plan in plain words: "
            "what you would change and in what order, in a few short steps, what it will look like for her when it is done, and anything she needs to decide first. "
            "Do not mention plan files, tools or modes. Under your reply she has a Build this plan button; when she presses it you will be asked to go ahead. ",
    'research': "DEEP RESEARCH. For this message she turned on deep research, so be thorough rather than quick. First work out the few questions that really need answering. "
                "Then search widely: many web searches (use the extended search mode for niche, recent or hard-to-find facts), and open and read the real sources "
                "(product pages, help centres, changelogs, reviews, talks) instead of trusting snippets. Run separate questions in parallel with helpers where that is faster. "
                "Cross-check claims across sources, and look at live products in her Chrome where that shows more than words (looking only). "
                "Say plainly what you could not check yourself. Reply with the takeaway first in plain words, then what you found grouped by theme, with links to the sources. ",
}
FRESH = '\x00fresh\x00'      # marks the hidden request that ends a long conversation with a hand-off note
FRESH_PROMPT = ("She is starting a fresh conversation about this same prototype, because this one has become very long. Write the hand-off note the new conversation will start from. "
                "It must stand on its own: the new conversation remembers nothing of this one. Plain text, no preamble, under 600 words, with these sections: "
                "'Where things stand' (which version is current and what it shows), 'Built in this chat' (the changes that matter, briefly), 'Still open' (anything unfinished or promised), "
                "'Decisions' (choices she made that must not be undone), 'How she likes to work' (preferences and rules she gave you, including anything she told you never to do), "
                "'Where to look' (the files or notes worth reading first, including any hand-off or status file this project already keeps). Be specific: name screens, versions and settings exactly as she calls them. Do not change any files. Reply with the note only.")


def step_label(b):
    n, i = b.get('name', ''), b.get('input', {}) or {}
    base = os.path.basename(i.get('file_path', '') or i.get('path', '') or '')
    if n == 'Read': return 'Read ' + (base or 'a file')
    if n in ('Edit', 'MultiEdit', 'NotebookEdit'): return 'Edited ' + (base or 'a file')
    if n == 'Write': return 'Wrote ' + (base or 'a file')
    if n == 'Bash': return i.get('description') or 'Ran a command'
    if n == 'Grep': return 'Searched for “' + str(i.get('pattern', ''))[:28] + '”'
    if n == 'Glob': return 'Looked for files'
    if n in ('Agent', 'Task'): return 'Asked a helper: ' + str(i.get('description', ''))[:40]
    if n == 'Skill': return 'Used the ' + str(i.get('skill', '')) + ' skill'
    if n.startswith('mcp__'): return 'Used ' + n.split('__')[1].replace('_', ' ')
    return n or 'Worked'


def chats(pk):
    with LOCK:
        if pk not in STATE:
            try:
                STATE[pk] = json.load(open(os.path.join(DATA, pk + '.json')))
            except Exception:
                STATE[pk] = {'chats': []}
            for c in STATE[pk]['chats']:                      # nothing is running after a restart
                c.pop('earlier', None)                           # earlier chats are no longer kept or shown (her call, 18 Nov 2026); a copy of the chat files from just before is in data/_before-earlier-chats-cleared-1118
                c.setdefault('born', time.time())                # when it was planted (chats from before this was recorded count from now)
                for m in c.get('msgs', []):                      # a questions block saved as raw code inside an older reply (the gap fixed 8 Dec 2026) is taken off; its cards were for a moment that has passed
                    if m and m[0] == 0 and isinstance(m[1], str) and '```questions' in m[1]:
                        m[1] = split_questions(m[1])[0]
                if c.get('fam') and c.get('ver') and not os.path.isdir(os.path.join(vers_dir(os.path.join(PROJECTS[pk], 'outputs', c['fam'])), c['ver'])):
                    c.pop('ver')                               # its version folder was renamed or removed: open the newest instead
                if c.get('state') == 'working':
                    c['state'] = 'done'
                c['partial'], c['queue'] = '', []
                first = next((m[1] for m in c.get('msgs', []) if m[0] == 1), '')
                if ('auto' not in c and not c.get('fam') and not c.get('hidden') and first.lower().startswith(c.get('title', '~').lower().rstrip('.'))) or c.get('auto'):
                    c['auto'] = True                           # still wearing its first-words name: give it a proper one
                    if any(m[0] == 0 for m in c['msgs']):
                        threading.Thread(target=smart_title, args=(pk, c), daemon=True).start()
            note_arts(STATE[pk])                                 # artifacts made before the list existed, or while the helper was off
        return STATE[pk]['chats']


def save(pk):
    with LOCK:
        os.makedirs(DATA, exist_ok=True)
        tmp = os.path.join(DATA, pk + '.json.tmp')
        json.dump(STATE[pk], open(tmp, 'w'), indent=1)
        os.replace(tmp, os.path.join(DATA, pk + '.json'))


def find(pk, cid):
    return next((c for c in chats(pk) if c['id'] == cid), None)


ART_RE = __import__('re').compile(r'```view[ \t]*\n([\s\S]*?)```')


def note_arts(st, only=None):
    """Artifacts (19 Nov 2026, her ask): every page a chat made for her to look at (the ```view blocks in its replies) is written down for the whole project,
    with the chat that made it and when. The list is kept apart from the chats, so an artifact stays on it after its chat starts fresh or is deleted.
    Returns True when something new was written down."""
    arts = st.setdefault('arts', [])
    known, new = {a.get('path') for a in arts}, False
    for c in ([only] if only else st.get('chats', [])):
        for m in c.get('msgs', []):
            if not m or m[0] != 0 or '```view' not in str(m[1]):
                continue
            for j in ART_RE.findall(str(m[1])):
                try:
                    v = json.loads(j)
                    path = v.get('path')
                except Exception:
                    continue
                if not isinstance(path, str) or not path.startswith('/') or path in known:
                    continue
                try:
                    at = os.path.getmtime(path)
                except Exception:
                    at = time.time()
                arts.append({'path': path, 'title': str(v.get('title') or 'A page')[:120], 'note': str(v.get('note') or '')[:200], 'chat': c.get('id', ''), 'by': str(c.get('title') or '')[:80], 'at': int(at)})
                known.add(path)
                new = True
    return new


def arts_out(pk):
    """the project's artifacts for the page: newest first, each with its chat's name as it is now, and without the ones whose file is gone"""
    cs = chats(pk)
    names = {c['id']: c.get('title', '') for c in cs}
    out = []
    for a in STATE[pk].get('arts', []):
        if not os.path.exists(a.get('path', '')):
            continue
        out.append(dict(a, by=names.get(a.get('chat'), a.get('by', '')), live=a.get('chat') in names))
    return sorted(out, key=lambda a: -a.get('at', 0))


def smart_title(pk, c):
    """After the first reply, ask a small fast model for a proper 2-4 word name."""
    try:
        first = next((m[1] for m in c['msgs'] if m[0] == 1), '')[:500].split('\n\n‹context›')[0]
        reply = next((m[1] for m in c['msgs'] if m[0] == 0), '')[:500]
        prompt = ('Name this conversation in 2 to 4 plain words, like a folder label (for example "Homepage test results" or "Corner radius fix"). '
                  'Reply with the name only: no quotes, no full stop, no extra words.\n\nShe asked: ' + first + '\n\nThe reply began: ' + reply)
        env = {k: v for k, v in os.environ.items() if not (k.startswith('CLAUDE_CODE') or k == 'CLAUDECODE')}
        import tempfile
        out = subprocess.run([CLAUDE, '-p', '--model', 'haiku', prompt], cwd=tempfile.gettempdir(), env=env, capture_output=True, text=True, timeout=90).stdout
        title = out.strip().split('\n')[0].strip(' "\'.`*')[:42]
        if title and len(title.split()) <= 7:
            with LOCK:
                if not c.get('auto'):
                    return                                   # she named it herself while this was thinking: her name stays
                c['title'], c['auto'] = title[0].upper() + title[1:], False
                c['short'] = c['title'] if len(c['title']) <= 16 else ' '.join(c['title'].split()[:2])[:16]
                save(pk)
    except Exception:
        pass


def name_it(c, text):
    c['auto'] = True
    words = text.strip().lstrip('/').split()
    t = ' '.join(words[:5])[:34].rstrip(' .,:;') or 'New chat'
    c['title'] = t[0].upper() + t[1:]
    c['short'] = (words[0][:9] if words else 'Chat').capitalize()


def claim(pk, c, before):
    """A chat that isn't tied to a prototype yet, and creates a new one, becomes that prototype's chat."""
    if c.get('fam') or c.get('hidden'):
        return
    try:
        new = [f for f in list_families(pk) if f['id'] not in before and not any(x.get('fam') == f['id'] for x in chats(pk))]
    except Exception:
        return
    if new:
        with LOCK:
            c['fam'], c['ctx'], c['auto'] = new[0]['id'], 'outputs/' + new[0]['id'], False
            save(pk)


LIVE_IN = {}                                                 # chat id -> the session that is working right now and still taking her messages: {'proc', 'sent', 'seen', 'open'}


def _user_line(text):
    """One message of hers, in the form Claude Code reads from a stream."""
    return json.dumps({'type': 'user', 'message': {'role': 'user', 'content': [{'type': 'text', 'text': text}]}}) + '\n'


def _shut_if_idle(live, anyway=False):
    """Background work ended after a reply finished and Claude was not woken to carry on: stop taking messages, so the session can end.
    anyway: something has been running in the background for half an hour after the reply finished (a preview server, say): stop taking messages all the same, as before."""
    with LOCK:
        if not (live['open'] and live['done'] and (anyway or not live['bg'])):
            return
        live['open'] = False
    try:
        live['proc'].stdin.close()
    except Exception:
        pass


def run(pk, c):
    """One Claude Code session per chat. Messages sent while it is busy wait in line."""
    env = {k: v for k, v in os.environ.items() if not (k.startswith('CLAUDE_CODE') or k == 'CLAUDECODE')}
    env['CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR'] = '1'   # 11/24: every command starts back in the project folder, so a `cd` never sticks; each folder switch made Claude Code re-send a big "new folder + tool list" note and chats filled up faster
    try:
        while True:
            with LOCK:
                if not c.get('queue'):
                    break
                text = c['queue'].pop(0)
                mode = ''
                if isinstance(text, dict):                       # a message sent with a mode (Plan first / Deep research) picked under the chat box
                    text, mode = str(text.get('text') or ''), str(text.get('mode') or '')
                c.update(state='working', partial='', doing='Thinking', steps=[], started=time.time())
            STOPPED.discard(c['id'])
            fresh = text.startswith(FRESH)
            if fresh:
                text = text[len(FRESH):]
                c['doing'] = 'Writing a hand-off note'
            if c.get('handoff') and not c.get('session'):      # the first message of a fresh conversation carries the note from the one before
                text = "(This is a fresh conversation picking up earlier work on this prototype. Hand-off note from the earlier conversation, written by you; read it, and look at the files it points to, before acting:)\n\n" + c['handoff'] + "\n\n(End of hand-off note. Her message:)\n\n" + text
            before = {f['id'] for f in list_families(pk)}
            sketches = sketch_snap(pk)
            had_sets = {(f['id'], o['slug']) for f in list_families(pk) for o in f['options']}
            if c.get('ctx') and not c.get('session'):
                text = f"(This chat is about the prototype in {c['ctx']} of this project.)\n\n{text}"
            cmd = [CLAUDE, '-p', '--input-format', 'stream-json', '--replay-user-messages', '--output-format', 'stream-json', '--verbose', '--include-partial-messages', '--append-system-prompt', HOUSE_RULES + MODE_RULES.get(mode, ''), '--add-dir', UPLOADS, '--settings', CHAT_SETTINGS, '--chrome']      # --chrome: a chat may LOOK at live sites in her own Chrome (guard.py keeps it off local pages)
            if c.get('session'):
                cmd += ['--resume', c['session']]
            cmd += ['--model', chat_model(c)]                    # the model she picked for this chat (stays until she picks another), else her default
            if mode == 'plan':
                cmd += ['--permission-mode', 'plan']
            elif not own_permission_mode():                      # a chat here has no way to show Claude Code's "may I edit this?" question, so without this every edit is refused (7 Dec 2026)
                cmd += ['--permission-mode', 'acceptEdits']
            if mode == 'research':
                cmd += ['--effort', 'max']
            reply, texts, cur, err = '', [], '', ''
            try:
                proc = subprocess.Popen(cmd, cwd=PROJECTS[pk], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                PROCS[c['id']] = proc
                # Her words go in as a stream and the door stays open while Claude works (18 Nov 2026), so a message she sends with Control+Enter can be
                # handed over mid-work: Claude Code gives it to Claude at its next step, without stopping what it is doing (see /api/send, "now").
                # Claude Code repeats each message back when Claude has actually been given it. `live` keeps the ones handed over and not yet given ('pending').
                # The door closes when the reply is finished (which lets the session end); anything still pending then goes to the front of the line instead, so nothing she sent is lost or answered twice.
                # A reply can finish more than once (8 Dec 2026): when Claude starts something in the background (a long command, a helper agent), Claude Code says the
                # reply is finished, then wakes Claude again when that work ends. 'bg' counts what is still running, and the door stays open until a reply finishes with
                # nothing left running, so Control+Enter keeps working through all of it (before, the door shut at the first finish and her messages waited till the very end).
                live = LIVE_IN[c['id']] = {'proc': proc, 'pending': [], 'first': True, 'open': True, 'done': False, 'bg': 0}
                proc.stdin.write(_user_line(text))
                proc.stdin.flush()
                for line in proc.stdout:
                    try:
                        ev = json.loads(line)
                    except Exception:
                        continue
                    t = ev.get('type')
                    if t == 'system' and ev.get('subtype') == 'background_tasks_changed':      # the list of things Claude has running in the background
                        with LOCK:
                            live['bg'] = len(ev.get('tasks') or [])
                            if not live['bg'] and live['done'] and live['open']:      # the last of it ended after the reply finished: Claude is woken to carry on; if it is not, the door shuts in a while so the chat still ends
                                threading.Timer(120, _shut_if_idle, args=(live,)).start()
                        continue
                    if t == 'assistant' and live['done'] and live['open']:      # woken again after a finish (background work ended, or one of her messages arrived): it is working again
                        live['done'] = False
                    if t == 'user' and ev.get('isReplay'):          # Claude has been given one of her messages
                        with LOCK:
                            if live['first']:
                                live['first'] = False
                            elif live['pending']:
                                live['pending'].pop(0)
                                if live['done']:                    # it was given only after the reply had finished, so Claude is now answering it as a new turn in the same session: the finished reply goes into the chat first
                                    if reply.strip():
                                        reply, early = split_questions(reply)      # its questions become cards like any reply's (8 Dec 2026: a reply finished while her next message waited kept its questions block as raw code)
                                        if early:
                                            c['ask'] = early
                                        c['msgs'].append([0, reply, {'secs': int(time.time() - c.get('started', time.time())), 'steps': len(c.get('steps', []))}])
                                    reply, texts, cur = '', [], ''
                                    c.update(partial='', doing='Thinking', steps=[], started=time.time())
                        continue
                    if t == 'user' and c.get('fam') is None:          # a step just finished (its result comes back as a 'user' event): if it made a new prototype, this chat becomes its chat now, so the prototype is never out in the world without its creature while Claude goes on writing (8 Dec 2026: before, this was only checked as the NEXT step began)
                        claim(pk, c, before)
                    use = (ev.get('message') or {}).get('usage') if t == 'assistant' else None
                    if use:                                         # how full the conversation is, as Claude Code reports it
                        c['used'] = int(use.get('input_tokens', 0)) + int(use.get('cache_read_input_tokens', 0)) + int(use.get('cache_creation_input_tokens', 0))
                    if ev.get('session_id'):
                        c['session'] = ev['session_id']
                    if t == 'stream_event':
                        e = ev.get('event', {})
                        if e.get('type') == 'content_block_delta' and e.get('delta', {}).get('type') == 'text_delta':
                            cur += e['delta'].get('text', '')
                            c['partial'] = cur
                            c['doing'] = 'Writing'
                        elif e.get('type') == 'content_block_start' and e.get('content_block', {}).get('type') == 'tool_use':
                            c['doing'] = TOOL_WORDS.get(e['content_block'].get('name', ''), 'Working')
                        elif e.get('type') == 'message_start':
                            cur = ''
                    elif t == 'assistant':
                        parts = [b.get('text', '') for b in ev.get('message', {}).get('content', []) if b.get('type') == 'text']
                        if any(parts):
                            texts.append(''.join(parts))
                        for b in ev.get('message', {}).get('content', []):
                            if b.get('type') == 'tool_use':
                                c.setdefault('steps', []).append(step_label(b))
                                c['doing'] = c['steps'][-1]
                                claim(pk, c, before)
                    elif t == 'result':
                        try:                                    # the real size of the conversation window, as Claude Code reports it for the model in use
                            c['win'] = max(int(m.get('contextWindow') or 0) for m in (ev.get('modelUsage') or {}).values()) or c.get('win', 0)
                        except Exception:
                            pass
                        reply = ev.get('result') or ''
                        if ev.get('is_error'):
                            err = reply or 'It stopped with an error.'
                        with LOCK:                              # the reply is finished: no more messages are taken by this session, unless something it started is still running in the background
                            live['done'] = True
                            if not live['bg']:
                                live['open'] = False
                            else:
                                threading.Timer(1800, _shut_if_idle, args=(live, True)).start()
                        if not live['open']:
                            try:
                                proc.stdin.close()
                            except Exception:
                                pass
                proc.wait(timeout=30)
                if not reply and not texts and not err:
                    err = (proc.stderr.read() or 'It stopped without answering.').strip()[-400:]
            except Exception as ex:
                err = str(ex)
            final = ('Something went wrong: ' + err) if err and not reply else (reply or (texts[-1] if texts else ''))
            PROCS.pop(c['id'], None)
            with LOCK:
                lv = LIVE_IN.get(c['id'])
                if lv and lv.get('proc') is proc:
                    LIVE_IN.pop(c['id'], None)
                    if lv['pending'] and c['id'] not in STOPPED:      # handed over but never given to Claude (the reply ended first): they go to the front of the line and are sent next
                        c['queue'] = lv['pending'] + c.get('queue', [])
            claim(pk, c, before)
            try:
                adopt_sketches(pk, sketches)
            except Exception:
                pass
            if c['id'] in STOPPED:
                final, err = 'Stopped.' + ((' Here is what I had written so far:\n\n' + cur) if cur.strip() else ''), 'stopped'
            final, cards = split_questions(final) if not err else (final, None)
            try:                                                # options made during this reply are remembered on it, so their card sits under this reply
                made = [o['slug'] for f in list_families(pk) for o in f['options'] if (f['id'], o['slug']) not in had_sets]
            except Exception:
                made = []
            with LOCK:
                if c.get('session'):
                    c.pop('handoff', None)
                if fresh and not err and final.strip():            # the long conversation is put away, readable; a new one begins from the note
                    c.pop('earlier', None)      # Start fresh keeps no earlier chats (her call, 18 Nov 2026): the hand-off note carries what matters, and any kept from before are cleared here
                    c['msgs'] = [[2, final], [0, 'Fresh start. I have the hand-off note from the earlier chat (tap it above to read it). What’s next?']]
                    c['handoff'] = final
                    c.pop('session', None)
                    c.pop('ask', None)
                    c.update(partial='', doing='', state='done', at=time.time(), used=0, epoch=time.time(), born=time.time())      # a fresh start is a new planting
                    save(pk)
                    continue
                if cards:
                    c['ask'] = cards
                else:
                    c.pop('ask', None)
                c['msgs'].append([0, final, {'secs': int(time.time() - c.get('started', time.time())), 'steps': len(c.get('steps', []))} | ({'opts': made} if made else {}) | ({'mode': mode} if mode in MODE_RULES else {}) | {'model': chat_model(c)}])
                note_arts(STATE[pk], c)                          # a page this reply made goes on the project's list of artifacts
                c.update(partial='', doing='', state='waiting' if (cards or final.rstrip().endswith('?')) and not err else 'done', at=time.time())
                save(pk)
            if c.get('auto') and not c.get('fam') and not c.get('hidden'):
                threading.Thread(target=smart_title, args=(pk, c), daemon=True).start()
    finally:
        with LOCK:
            RUNNING.discard(c['id'])
            if c.get('queue'):                                 # something arrived at the last moment
                RUNNING.add(c['id'])
                threading.Thread(target=run, args=(pk, c), daemon=True).start()


def front(path):
    """name + description from the top of a skill or command file"""
    name, desc = '', ''
    try:
        lines = open(path, encoding='utf-8').read(4000).split('\n')
        if lines and lines[0].strip() == '---':
            for ln in lines[1:]:
                if ln.strip() == '---':
                    break
                if ln.startswith('name:'):
                    name = ln[5:].strip().strip('"\'')
                elif ln.startswith('description:'):
                    desc = ln[12:].strip().strip('"\'')
        if not desc:
            desc = next((ln.strip('# ').strip() for ln in lines if ln.strip() and ln.strip() != '---' and ':' not in ln[:14]), '')
    except Exception:
        pass
    return name, desc


def list_skills(pk):
    out, seen = [], set()
    try:                                                     # names she asked not to see in this chat's / list (hidden-skills.json); they stay installed
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hidden-skills.json'), encoding='utf-8') as hf:
            seen.update(str(n) for n in json.load(hf).get('hide', []))
    except Exception:
        pass
    for base in (os.path.join(PROJECTS[pk], '.claude'), os.path.expanduser('~/.claude')):
        cdir, sdir = os.path.join(base, 'commands'), os.path.join(base, 'skills')
        if os.path.isdir(cdir):
            for f in sorted(os.listdir(cdir)):
                if f.endswith('.md') and f[:-3] not in seen:
                    seen.add(f[:-3]); out.append({'name': f[:-3], 'desc': front(os.path.join(cdir, f))[1][:140]})
        if os.path.isdir(sdir):
            for d in sorted(os.listdir(sdir)):
                f = os.path.join(sdir, d, 'SKILL.md')
                if os.path.isfile(f) and d not in seen:
                    seen.add(d); out.append({'name': d, 'desc': front(f)[1][:140]})
    return out


import re as _re, datetime as _dt
# A version folder. The folder's name is the name Cozeeclaw shows. Since 18 Nov 2026 (her call, settled the same day after a first try at 1, 1a, 1b): a capital V and the
# design's number, plus a dot and a small letter when that design has more than one variation: V1 alone, or V1.a and V1.b; the next design is V2, or V2.a and V2.b.
# Earlier names are still read: a concept letter and a number (A1, A2, B1), the lower-case v1, v2b before that, and the short-lived 1, 1a, 2.
_VER = _re.compile(r'^(?:V(\d+)(?:\.([a-z]))?|([A-Za-z]{1,2})(\d+)([a-z]?)|(\d+)([a-z]?))$')
def _vkey(v):                                                # newest first = highest design number, then last letter (for the oldest names: last letter, then highest number). A prototype holding more than one kind puts the newer kind of name after the older.
    m = _VER.match(v)
    if m.group(1):
        return (2, '', int(m.group(1)), m.group(2) or '')
    return (1, '', int(m.group(6)), m.group(7)) if m.group(6) else (0, m.group(3).upper(), int(m.group(4)), m.group(5))


def pretty_slug(slug):
    """A prototype's name, read straight from its folder: calm-inbox -> Calm inbox."""
    words = SETTINGS.get('name_words') if isinstance(SETTINGS.get('name_words'), dict) else {}      # her own spellings for words in folder names (settings.json "name_words", e.g. a made-up word -> its proper casing); private, so no work words sit in the code
    t = ' '.join(words.get(w, w) for w in _re.split(r'[-_]+', slug) if w)
    return t[:1].upper() + t[1:]


def slug_of(name):
    """The folder name for a prototype's name: Calm inbox -> calm-inbox."""
    t = _re.sub(r'\b([ab])[- ]roll\b', r'\1roll', name.lower())
    return _re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:60].strip('-')


def work_path(fam_path, name, *old):
    """A prototype keeps ALL its working material in ONE folder, _working, inside its dated folder (her call, 11/16): tests/ (Cozeeclaw's Tests), sketches/,
    figma/ and shared.json (the link to the prototypes repo). Everything beside it is the prototype itself.
    A prototype that still has one of these under an older name at the top level (_tests, _options, _sketches, _shared.json) is read from there."""
    new = os.path.join(fam_path, '_working', name)
    if not os.path.exists(new):
        for o in old:
            if os.path.exists(os.path.join(fam_path, o)):
                return os.path.join(fam_path, o)
    return new


def vers_dir(fam_path):
    """Where a prototype's version folders are: inside its folder "versions" (her call, 11/16), or straight in the dated folder for a prototype laid out the older way."""
    v = os.path.join(fam_path, 'versions')
    return v if os.path.isdir(v) else fam_path


def tests_dir(fam_path):
    return work_path(fam_path, 'tests', '_tests', '_options')


def sketches_dir(fam_path):
    return work_path(fam_path, 'sketches', '_sketches')


def list_families(pk):
    """Prototypes = dated folders in the project's outputs; versions = the folders inside named like v1 or B1. Newest first.
    A prototype's name is its folder's name read aloud (pretty_slug), unless she typed an exact one (Rename in its chat's menu, /api/famname)."""
    out, base = [], os.path.join(PROJECTS[pk], 'outputs')
    if not os.path.isdir(base):
        return out
    chats(pk)                                                # makes sure what Cozeeclaw keeps about each prototype (name, opening screen) is loaded
    for d in sorted(os.listdir(base), reverse=True):
        m = _re.match(r'^(\d{4})-(\d{2})-(\d{2})_(.+)$', d)
        full = os.path.join(base, d)
        if not m or not os.path.isdir(full):
            continue
        vd = vers_dir(full)
        vers = [v for v in os.listdir(vd) if _VER.match(v) and os.path.isfile(os.path.join(vd, v, 'index.html'))]
        vers.sort(key=_vkey, reverse=True)
        labels = {}
        for v in vers:                                        # the newest version that keeps a list of names
            if labels:
                break
            for f in os.listdir(os.path.join(vd, v)):
                if f.endswith('.js'):
                    try:
                        txt = open(os.path.join(vd, v, f), encoding='utf-8', errors='ignore').read()
                    except Exception:
                        continue
                    if 'VERSION_LIST' in txt:
                        for vid, code, name in _re.findall(r"\['((?:[A-Za-z]{1,2})?\d+(?:\.?[a-z])?)',\s*'([^']+)',\s*'([^']*)'", txt):
                            labels[vid] = (code, name)
        if labels:
            top = max(_vkey(v) for v in labels if _VER.match(v))
            vers = [v for v in vers if v in labels or _vkey(v) > top]      # a folder the list does not name is shown only when it is newer than everything in the list (a fresh copy)
        if not vers and not os.path.isfile(os.path.join(full, 'index.html')):
            continue
        sets, od = [], tests_dir(full)       # temporary sets of variations, tried on copies before anything goes into a version
        try:                                                # topic names given to older sets after the fact (a set's own "topic" wins)
            topics = json.load(open(os.path.join(od, '_topics.json'), encoding='utf-8'))
        except Exception:
            topics = {}
        for sd in (sorted(os.listdir(od)) if os.path.isdir(od) else []):
            try:
                jf = os.path.join(od, sd, 'options.json')
                j = json.load(open(jf, encoding='utf-8'))
                inside = lambda rel: os.path.realpath(os.path.join(od, sd, _re.split(r'[?#]', rel)[0])).startswith(os.path.realpath(full) + os.sep)
                items = [{'id': str(o['id']), 'name': str(o.get('name') or o['id']), 'note': str(o.get('note') or ''), 'rel': str(o['path']),
                          'file': os.path.normpath(os.path.join(od, sd, _re.split(r'[?#]', str(o['path']))[0])) + str(o['path'])[len(_re.split(r'[?#]', str(o['path']))[0]):]}
                         for o in j.get('options', []) if o.get('id') and o.get('path') and not str(o['path']).startswith('/') and inside(str(o['path']))][:8]
                if items:
                    size = j.get('size') if isinstance(j.get('size'), list) and len(j.get('size')) == 2 and all(isinstance(n, (int, float)) and 40 <= n <= 4000 for n in j.get('size')) else None
                    sets.append({'slug': sd, 'size': size, 'title': str(j.get('title') or sd), 'from': str(j.get('from') or ''), 'pick': str(j.get('pick') or ''), 'mtime': int(os.path.getmtime(jf)), 'options': items,
                                 'topic': str(j.get('topic') or topics.get(sd) or _re.sub(r'[-_]+', ' ', _re.sub(r'-\d+$', '', sd)).strip().capitalize())})
            except Exception:
                continue
        sets.sort(key=lambda o: -o['mtime'])                 # newest first
        date = _dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        meta = STATE.get(pk, {}).get('fams', {}).get(d, {})  # what Cozeeclaw keeps about a prototype: the exact name she typed, the screen it opens on, its page in Figma
        out.append({'id': d, 'options': sets, 'path': full, 'date': date.strftime('%b ') + str(date.day), 'slug': m.group(4), 'name': meta.get('name') or pretty_slug(m.group(4)), 'hash': meta.get('hash') or '', 'figma': meta.get('figma') or '', 'tdir': os.path.relpath(od, full).replace(os.sep, '/'), 'vdir': '' if vd == full else os.path.relpath(vd, full).replace(os.sep, '/'),
                    'versions': [{'id': v, 'code': labels.get(v, (v, ''))[0], 'name': labels.get(v, (v, ''))[1]} for v in vers] or [{'id': '', 'code': 'V1', 'name': ''}]})
    return out


CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
THUMBS = {}


def thumb(self):
    """A fresh picture of a prototype screen, taken with a hidden browser window."""
    from urllib.parse import urlparse, parse_qs, unquote
    u = (parse_qs(urlparse(self.path).query).get('u') or [''])[0]
    if not u.startswith(f'http://localhost:{PORT}/') and not u.startswith('http://localhost:'):
        return self.send_error(400)
    os.makedirs(os.path.join(DATA, 'thumbs'), exist_ok=True)
    out = os.path.join(DATA, 'thumbs', uuid.uuid5(uuid.NAMESPACE_URL, u).hex + '.png')
    if time.time() - THUMBS.get(u, 0) > 8:
        THUMBS[u] = time.time()
        tmp = out + '.new.png'
        try:
            subprocess.run([CHROME, '--headless=new', '--hide-scrollbars', '--window-size=1440,900', '--virtual-time-budget=9000', '--screenshot=' + tmp, u],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=40)
            good = os.path.isfile(tmp)
            try:                                            # a blank or nearly uniform picture means the page had not drawn yet: keep the last good one
                from PIL import Image, ImageStat
                good = good and ImageStat.Stat(Image.open(tmp).convert('L').resize((160, 100))).stddev[0] > 14
            except ImportError:
                pass
            if good:
                os.replace(tmp, out)
            elif os.path.isfile(tmp):
                os.remove(tmp)
        except Exception:
            pass
    if not os.path.isfile(out):
        return self.send_error(404)
    data = open(out, 'rb').read()
    self.send_response(200)
    self.send_header('Content-Type', 'image/png')
    self.send_header('Content-Length', str(len(data)))
    self.end_headers()
    self.wfile.write(data)


def _same_as_repo(here, there):
    """True when a file here says the same thing as its copy in the prototype repo. Saving a file, or changing it and changing it back, moves its
    date but not its content, and that alone must not turn the Push button amber (her call, 11/16). Text is compared with the things a push itself
    rewrites evened out: the ?v=123 numbers that only refresh the browser, the path to assets (a version folder sits one or two levels deeper here), and the
    cutout pictures' ending. A file with no same-named copy there (media that went to the CDN, a picture stored as another kind) cannot be compared,
    so its date decides, as before."""
    try:
        if not os.path.isfile(there):
            return False
        if os.path.getsize(here) > 4000000:
            return os.path.getsize(here) == os.path.getsize(there)
        with open(here, 'rb') as fa, open(there, 'rb') as fb:
            a, b = fa.read(), fb.read()
        if a == b:
            return True
        if os.path.splitext(here)[1].lower() not in ('.js', '.css', '.html', '.json', '.md', '.svg', '.txt'):
            return False
        norm = lambda t: _re.sub(r'\?v=\d+', '?v=', t.decode('utf-8', 'replace')).replace('../../../assets/', '../assets/').replace('../../assets/', '../assets/').replace("-crop.png'", "-crop.webp'")
        return norm(a) == norm(b)
    except Exception:
        return False


def shared_state(pk, fam, ver, files=False):
    """What does the prototype repo hold of this prototype, and how does the version she is looking at compare?
    A prototype has one place in the repo (one folder, one live link) and ANY of its versions can be the one that is there: she may keep pushing B1, or
    push B2 over it later. <dated folder>/_working/shared.json keeps the links: one entry per version that has been pushed ({"v5": {"repo", "folder", "url"}}) and
    "_live": {"<repo folder>": "<version folder that is there now>"}. With one entry and no "_live" (the file as it was first written) that entry is the one there.
    Answers: this version is the one in the repo -> shared, when it was last pushed (the newest pushed change to that folder in the local clone) and how many of
    its files were edited here since; another version is there -> not shared, plus "other" saying which one, since when, and the link."""
    none = {'shared': False}
    if not _re.match(r'^[\w.-]+$', fam or '') or (ver and not _VER.match(ver)):
        return none
    base, key = os.path.join(PROJECTS[pk], 'outputs', fam), ver or 'v1'
    try:
        raw = json.load(open(work_path(base, 'shared.json', '_shared.json'), encoding='utf-8'))
        links = {k: v for k, v in raw.items() if not k.startswith('_') and isinstance(v, dict) and v.get('folder')}
        fold = lambda v: str(v['folder']).strip('/')
        link = links.get(key)
        if not link:                                         # this version was never pushed: it still belongs to the prototype's one place in the repo
            if len({fold(v) for v in links.values()}) != 1:
                return none
            link = next(iter(links.values()))
        folder = fold(link)
        repo = os.path.expanduser(str(link.get('repo') or (SETTINGS.get('prototype_repo') or {}).get('folder') or ''))
        same = [k for k, v in links.items() if fold(v) == folder]
        live = raw.get('_live', {}).get(folder) if isinstance(raw.get('_live'), dict) else None
    except Exception:
        return none
    vbase = vers_dir(base)
    src, dest = os.path.join(vbase, ver), os.path.join(repo, folder)
    git = lambda *a: subprocess.run(['git', '-C', repo] + list(a), capture_output=True, text=True, timeout=6).stdout.strip()
    try:
        last = git('log', '-1', '--format=%ct|%an', 'origin/main', '--', folder)
        if not last or not os.path.isdir(src):
            return none
        at, by = int(last.split('|')[0]), last.split('|', 1)[1]
        me = git('config', 'user.name')
        try:
            cdn = set(json.load(open(os.path.join(dest, 'cdn.json'), encoding='utf-8')))
        except Exception:
            cdn = set()
        there = set()                                        # every file in the repo copy, by folder + name without its ending (a .png here may be a .webp there)
        for r, ds, fs in os.walk(dest):
            for f in fs:
                there.add(os.path.join(os.path.relpath(r, dest), os.path.splitext(f)[0]))

        def edited(src, since, out=None):                    # how many of a version's files that went to the repo were touched after that moment AND really differ from the repo copy (their names go in `out` when given)
            n = 0
            for r, ds, fs in os.walk(src):
                ds[:] = [d for d in ds if not d.startswith(('.', '__'))]
                for f in fs:
                    rel = os.path.relpath(os.path.join(r, f), src)
                    if f.startswith('.') or not (rel in cdn or os.path.join(os.path.relpath(r, src), os.path.splitext(f)[0]) in there):
                        continue                             # never went to the repo (a lab page, a tool): editing it changes nothing about what was shared
                    if os.path.getmtime(os.path.join(r, f)) > since and not _same_as_repo(os.path.join(r, f), os.path.join(dest, rel)):
                        n += 1
                        if out is not None:
                            out.append(rel)
            return n
        if live not in same:                                 # nothing written down: the only version ever pushed, or else the one whose files are closest to the repo copy
            live = same[0] if len(same) == 1 else min(same, key=lambda k: edited(os.path.join(vbase, k), 0) if os.path.isdir(os.path.join(vbase, k)) else 10 ** 9)
        who, url = by if by and by != me else '', str(link.get('url') or links[live].get('url') or '')
        if live != key:
            return {'shared': False, 'other': {'v': live, 'folder': folder, 'url': url, 'at': at, 'by': who}}
        if files:                                            # for shared_changes: which files, and where their repo copies are
            out = []
            edited(src, at + 2, out)
            return {'shared': True, 'at': at, 'files': out, 'src': src, 'dest': dest}
        return {'shared': True, 'folder': folder, 'url': url, 'at': at, 'changed': edited(src, at + 2), 'by': who}
    except Exception:
        return none


_CHG, _CHG_LOCK = {}, threading.Lock()                       # plain-words change lists, kept by a fingerprint of the edits so the same edits are only described once


def shared_changes(pk, fam, ver):
    """What changed in the version she is looking at since it was last pushed, as 1-4 plain sentences ("The picker now ...").
    Built from the real differences between her files and the repo copy (with what a push rewrites evened out, as in _same_as_repo), described by a small fast model
    in the background. Asked only when she opens the Push card; the answer is kept until the files change again. Answers {'state': 'writing'|'ready'|'failed'|'none', 'items': [...]}."""
    import difflib, hashlib
    s = shared_state(pk, fam, ver, files=True)
    if not s.get('shared') or not s.get('files'):
        return {'state': 'none'}
    norm = lambda t: _re.sub(r'\?v=\d+', '?v=', t).replace('../../../assets/', '../assets/').replace('../../assets/', '../assets/').replace("-crop.png'", "-crop.webp'")
    parts = []
    for rel in sorted(s['files']):
        a, b = os.path.join(s['dest'], rel), os.path.join(s['src'], rel)
        if os.path.splitext(rel)[1].lower() in ('.js', '.css', '.html', '.json', '.md', '.svg', '.txt') and os.path.isfile(a) and os.path.getsize(b) < 4000000:
            old = norm(open(a, encoding='utf-8', errors='replace').read()).splitlines()
            new = norm(open(b, encoding='utf-8', errors='replace').read()).splitlines()
            parts.append('\n'.join(difflib.unified_diff(old, new, 'pushed/' + rel, 'now/' + rel, n=2, lineterm='')))
        else:
            parts.append(f'{rel}: a picture, video or other media file was replaced')
    diff = '\n\n'.join(parts)[:40000]
    key = hashlib.sha1(('gist-2|' + diff).encode('utf-8', 'replace')).hexdigest()      # bump the 'gist-N' when the wording rules in _describe_changes change, so old answers are not reused
    with _CHG_LOCK:
        hit = _CHG.get(key)
        if hit and not (hit['state'] == 'failed' and time.time() - hit.get('t', 0) > 60):
            return hit
        _CHG[key] = {'state': 'writing'}
    threading.Thread(target=_describe_changes, args=(key, diff), daemon=True).start()
    return {'state': 'writing'}


def _describe_changes(key, diff):
    prompt = ('A product designer edited her clickable HTML prototype after pushing it to her team\'s shared prototype site. Below are the code differences '
              'between the pushed copy and her copy now. Give her the high-level gist: 1 to 4 points, one change per point, each ONE short sentence of at most 15 words, '
              'in plain everyday words, about what someone clicking through the prototype would notice: screens, buttons, text, layout, motion, behaviour. '
              'Lead with the biggest change. Leave out small details (hover dims, exact labels) unless they are the whole change. Never mention code, files, '
              'functions, variables or other technical words. If some changes make no visible difference (renaming, tidying, internal fixes), '
              'cover all of them in ONE last point that starts with "Behind the scenes:". '
              'Reply with ONLY a JSON array of strings, nothing else.\n\n' + diff)
    res = {'state': 'failed', 't': time.time()}
    try:
        import tempfile
        env = {k: v for k, v in os.environ.items() if not (k.startswith('CLAUDE_CODE') or k == 'CLAUDECODE')}
        out = subprocess.run([CLAUDE, '-p', '--model', 'haiku', prompt], cwd=tempfile.gettempdir(), env=env, capture_output=True, text=True, timeout=150).stdout
        items = json.loads(out[out.index('['):out.rindex(']') + 1])
        items = [str(x).strip() for x in items if str(x).strip()][:5]
        if items:
            res = {'state': 'ready', 'items': items}
    except Exception:
        pass
    with _CHG_LOCK:
        _CHG[key] = res


def holdings(pk):
    """What a world can show a chat as holding (the cosmos world): the project's notes and sources, and each prototype's assets. It only lists files,
    and only ones inside the project's own folder that the page is already allowed to open (FILES_OK)."""
    base = PROJECTS[pk]
    inside = lambda p: (os.path.realpath(p) + os.sep).startswith(base + os.sep) and (os.path.realpath(p) + os.sep).startswith(FILES_OK + os.sep)

    def entry(p, where):
        return {'name': os.path.basename(p), 'path': p, 'where': where}

    def under(folder, where, cap=60):
        out = []
        for d, dirs, names in os.walk(folder):
            dirs[:] = sorted(x for x in dirs if not x.startswith(('.', '_')) and x != 'node_modules') if d.count(os.sep) - folder.count(os.sep) < 3 else []
            for n in sorted(names):
                p = os.path.join(d, n)
                if n.startswith('.') or n == 'README.md' or not inside(p):      # the READMEs only explain the empty folders
                    continue
                sub = os.path.relpath(d, folder)
                out.append(entry(p, where if sub == '.' else where + ' / ' + sub))
                if len(out) >= cap:
                    return out
        return out

    notes = [entry(p, 'Project notes') for p in (os.path.join(base, n) for n in ('STATUS.md', 'JOURNAL.md', 'CLAUDE.md')) if os.path.isfile(p) and inside(p)]
    outputs, assets = os.path.join(base, 'outputs'), {}
    for fam in (os.listdir(outputs) if os.path.isdir(outputs) else []):
        got = under(os.path.join(outputs, fam, 'assets'), 'Prototype assets')
        if got:
            assets[fam] = got
    return {'context': notes + under(os.path.join(base, 'sources'), 'Sources'), 'assets': assets}


def _worlds():
    """the worlds this copy has: a folder cozeeclaw/worlds/<name>-world holding <name>.js. The page shows a button only for these."""
    wd = os.path.join(ROOT, 'cozeeclaw', 'worlds')
    try:
        return sorted(d[:-6] for d in os.listdir(wd) if d.endswith('-world') and os.path.isfile(os.path.join(wd, d, d[:-6] + '.js')))
    except OSError:
        return ['meadow']


# ---- Her two computers (8 Dec 2026, her ask): has the other computer's work come in? ----
# A job outside Cozeeclaw (git-autosync) brings in what was uploaded from the other computer, but only when it can do so without combining anything:
# with a save here that is not uploaded yet, or unsaved changes here, it skips, silently after one easy-to-miss Mac notification. The page shows a small
# "Other computer" button while that is so (part 20), and "Bring it in" joins the two here. Nothing here ever uploads.
SYNC = {'tip': '', 'since': 0}


def _git(*a, timeout=20):
    return subprocess.run(['git', '-C', ROOT, *a], capture_output=True, text=True, timeout=timeout)


def sync_state():
    """{'stuck': bool, 'behind': saves on GitHub not here, 'ahead': saves here not uploaded, 'dirty': unsaved changes here}. Reads only: no network."""
    try:
        up = _git('rev-parse', '--abbrev-ref', '@{u}')
        if up.returncode:
            return {'stuck': False}                               # not tied to GitHub (a copy without a remote): nothing to show
        ahead, behind = map(int, _git('rev-list', '--left-right', '--count', 'HEAD...@{u}').stdout.split())
        dirty = bool(_git('status', '--porcelain', '--untracked-files=no').stdout.strip())
    except Exception:
        return {'stuck': False}
    tip = _git('rev-parse', '@{u}').stdout.strip() if behind else ''
    if tip != SYNC['tip']:
        SYNC.update(tip=tip, since=time.time())
    # stuck = it cannot come in on its own (both sides have saves, or unsaved changes here), or it has waited longer than the 15-minute job should take
    stuck = bool(behind) and (ahead > 0 or dirty or time.time() - SYNC['since'] > 25 * 60)
    return {'stuck': stuck, 'behind': behind, 'ahead': ahead, 'dirty': dirty}


def _anyone_working():
    return any(c['id'] in RUNNING or c.get('state') == 'working' for p in PROJECTS for c in chats(p))


def _restart_when_quiet():
    """The helper only uses new serve.py / guard.py after a restart. Never while a chat is working (her rule): wait, then exit; launchd starts it again."""
    def wait():
        while _anyone_working():
            time.sleep(5)
        time.sleep(1.5)                                          # let the page's answer go out first
        os._exit(0)
    threading.Thread(target=wait, daemon=True).start()


def sync_in():
    """'Bring it in': fetch, then join GitHub's saves into this computer's. A merge, never a rewrite; any clash is undone at once and left for a chat."""
    if _git('status', '--porcelain', '--untracked-files=no').stdout.strip():
        return {'ok': False, 'why': 'unsaved'}
    f = _git('fetch', 'origin', timeout=60)
    if f.returncode:
        return {'ok': False, 'why': 'offline'}
    before = _git('rev-parse', 'HEAD').stdout.strip()
    n = int(_git('rev-list', '--count', 'HEAD..@{u}').stdout.strip() or 0)
    if not n:
        return {'ok': True, 'n': 0}
    m = _git('merge', '--no-edit', '@{u}', timeout=60)
    if m.returncode:
        _git('merge', '--abort')
        return {'ok': False, 'why': 'clash'}
    changed = _git('diff', '--name-only', before, 'HEAD').stdout.split()
    restart = any(x in ('serve.py', 'guard.py') for x in changed)
    if restart:
        _restart_when_quiet()
    SYNC.update(tip='', since=0)
    return {'ok': True, 'n': n, 'restart': restart, 'waiting': restart and _anyone_working(),
            'page': any(x.startswith('cozeeclaw/') for x in changed), 'app': any(x.startswith('app/') for x in changed)}


def api(h, method, path, body):
    from urllib.parse import urlparse, parse_qs
    u = urlparse(path)
    pk = (parse_qs(u.query).get('p') or [body.get('p', '')])[0]
    if u.path == '/api/prefs':                              # her default model (Model and mode card · Make default)
        if method == 'POST' and body.get('default_model') in MODELS:
            PREFS['default_model'] = body['default_model']
            os.makedirs(os.path.dirname(PREFS_FILE), exist_ok=True)
            with open(PREFS_FILE + '.tmp', 'w') as f:
                json.dump(PREFS, f, indent=1)
            os.replace(PREFS_FILE + '.tmp', PREFS_FILE)
        return 200, {'default_model': PREFS['default_model'], 'models': list(MODELS)}
    if u.path == '/api/sync':                               # is the other computer's work stuck outside? (part 20 asks every minute; POST = Bring it in)
        return 200, sync_in() if method == 'POST' else sync_state()
    if u.path == '/api/projects':                           # the projects in settings.json, for the page's project menu (nothing personal is written into the page)
        return 200, {'projects': [{'key': p['key'], 'full': p.get('name') or p['key'], 'label': p.get('short') or p.get('name') or p['key'], 'world': p.get('world') or 'meadow',
                                   'dir': PROJECTS[p['key']], 'next': p.get('next') or [], 'greeting': p.get('greeting') or '',
                                   'briefing': ('/f' + os.path.join(PROJECTS[p['key']], 'data', 'briefings') + '/') if p.get('briefing') else ''} for p in PROJECT_LIST],
                     'repo': bool((SETTINGS.get('prototype_repo') or {}).get('name')),      # a prototype repo is hooked up (settings prototype_repo); without one the Push button explains how (part 16)
                     'starter': bool(SETTINGS.get('starter')),      # a new install: the page shows the welcome tour, the + (make a new world) button and the example chats (part 19). Off on her own Mac.
                     'worlds': _worlds(), 'app': ROOT}
    if u.path == '/api/project-places':                     # where a new project's folder can be made (settings.json "new_project_folders"; without it, the files folder)
        return 200, {'places': [x.get('label') or x.get('folder') for x in _places()]}
    if method == 'POST' and u.path == '/api/delfam':         # the small bin beside a put-away prototype: the prototype's folder goes to the Trash, its put-away chats go with it
        fam = str(body.get('fam') or '')
        if pk not in PROJECTS:
            return 404, {'error': 'no such project'}
        with LOCK:
            if any(x.get('fam') == fam and (x['id'] in RUNNING or x.get('state') == 'working') for x in chats(pk)):
                return 409, {'error': 'A chat on it is still working.'}
            if not trash_family(pk, fam):
                return 500, {'error': 'It could not be moved to the Trash.'}
            for x in list(chats(pk)):
                if x.get('fam') == fam:
                    if x.get('away'):
                        chats(pk).remove(x)
                    else:
                        x.pop('fam', None); x.pop('ver', None); x.pop('ctx', None)
            save(pk)
        return 200, {'ok': True}
    if method == 'POST' and u.path == '/api/renameproject':  # the pencil beside a project in the project menu: changes the name Cozeeclaw shows. The folder on disk keeps its name (chats, jobs and other tools find the project by that folder).
        key, name = str(body.get('key') or ''), ' '.join(str(body.get('name') or '').split())[:60]
        if key not in PROJECTS or not name:
            return 400, {'error': 'It needs a name.'}
        with LOCK:
            short = name if len(name) <= 18 else name.split()[0][:16]
            try:
                sp = os.path.join(ROOT, 'settings.json')
                cur = load_settings()
                rows = cur.get('projects') or [dict(x) for x in PROJECT_LIST]
                for x in rows:
                    if x.get('key') == key:
                        x['name'], x['short'] = name, short
                cur['projects'] = rows
                with open(sp + '.tmp', 'w', encoding='utf-8') as f:
                    json.dump(cur, f, indent=2, ensure_ascii=False)
                os.replace(sp + '.tmp', sp)
            except Exception as e:
                return 500, {'error': 'Could not rename it: ' + str(e)}
            for x in PROJECT_LIST:
                if x.get('key') == key:
                    x['name'], x['short'] = name, short
        return 200, {'key': key, 'name': name}
    if method == 'POST' and u.path == '/api/newproject':    # "New project" in the project menu: makes the folder, adds the project to settings.json, and shows it without a restart
        name = ' '.join(str(body.get('name') or '').split())[:60]
        if not name:
            return 400, {'error': 'It needs a name.'}
        slug = _re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')[:40] or 'project'
        places = _places()
        base = os.path.expanduser(places[min(max(int(body.get('place') or 0), 0), len(places) - 1)]['folder'])
        with LOCK:
            key, n = slug.replace('-', '')[:18] or 'project', 1
            while key in PROJECTS:
                n += 1; key = (slug.replace('-', '')[:16] or 'project') + str(n)
            folder = os.path.join(base, slug)
            if os.path.realpath(folder) in PROJECTS.values():
                return 409, {'error': 'That folder is already one of your projects.'}
            try:
                os.makedirs(os.path.join(folder, 'outputs'), exist_ok=True)      # an existing folder of that name is simply taken up as the project; nothing in it is touched
                entry = {'key': key, 'name': name, 'short': name if len(name) <= 16 else name.split()[0][:16], 'folder': folder.replace(os.path.expanduser('~'), '~', 1), 'world': body.get('world') if body.get('world') in ('meadow', 'ocean', 'forest') else 'meadow'}
                sp = os.path.join(ROOT, 'settings.json')
                cur = load_settings()
                cur['projects'] = (cur.get('projects') or [dict(x) for x in PROJECT_LIST]) + [entry]
                with open(sp + '.tmp', 'w', encoding='utf-8') as f:
                    json.dump(cur, f, indent=2, ensure_ascii=False)
                os.replace(sp + '.tmp', sp)
            except Exception as e:
                return 500, {'error': 'Could not make the project: ' + str(e)}
            PROJECT_LIST.append(entry)
            PROJECTS[key] = os.path.realpath(folder)
        return 200, {'key': key, 'folder': entry['folder']}
    if pk not in PROJECTS:
        return 404, {'error': 'unknown project'}
    if u.path == '/api/shared':                             # only reads, and asks git, so it does not wait behind the chats
        qs = parse_qs(u.query)
        return 200, shared_state(pk, (qs.get('fam') or [''])[0], (qs.get('v') or [''])[0])
    if u.path == '/api/shared-changes':                     # what changed since the last push, in plain words (asked when she opens the Push card)
        qs = parse_qs(u.query)
        return 200, shared_changes(pk, (qs.get('fam') or [''])[0], (qs.get('v') or [''])[0])
    if u.path == '/api/holdings':                           # only lists files, for a world that shows what a chat holds
        return 200, holdings(pk)
    with LOCK:
        if u.path == '/api/families':
            return 200, {'families': list_families(pk)}
        if u.path == '/api/skills':
            return 200, {'skills': list_skills(pk)}
        if u.path == '/api/state':
            return 200, {'chats': [{k: v for k, v in c.items() if k not in ('queue', 'earlier', 'handoff')} | {'queued': len(c.get('queue', [])), 'earlier': [{'when': e.get('when', ''), 'n': sum(1 for m in e.get('msgs', []) if m[0] != 2)} for e in c.get('earlier', [])]} for c in chats(pk)], 'arts': arts_out(pk)}
        if u.path == '/api/earlier':
            qs = parse_qs(u.query)
            c = find(pk, (qs.get('id') or [''])[0])
            try:
                return 200, {'msgs': [[m[0], m[1]] for m in c['earlier'][int((qs.get('i') or ['0'])[0])]['msgs']]}
            except Exception:
                return 404, {'error': 'no such chat'}
        if u.path == '/api/new':
            c = {'id': uuid.uuid4().hex[:10], 'title': 'New chat', 'short': 'New', 'state': 'idle', 'msgs': [], 'partial': '', 'queue': [], 'born': time.time()}
            c.update({k: v for k, v in body.get('chat', {}).items() if k in ('id', 'title', 'short', 'kind', 'shape', 'x', 'z', 'fam', 'ver', 'ctx', 'hidden')})
            if not find(pk, c['id']):
                chats(pk).append(c)
                save(pk)
            return 200, find(pk, c['id'])
        if u.path == '/api/options_clear':                  # "Clear these options": the set goes to the Trash, so it can still be pulled back out
            fam = next((f for f in list_families(pk) if f['id'] == body.get('fam')), None)
            slug = str(body.get('slug') or '')
            if not fam or not _re.match(r'^[A-Za-z0-9._-]+$', slug) or slug.startswith('.'):
                return 400, {'error': 'bad set'}
            src = os.path.join(tests_dir(fam['path']), slug)
            if os.path.isdir(src):
                shutil.move(src, os.path.join(os.path.expanduser('~/.Trash'), f"options-{slug}-{time.strftime('%Y%m%d-%H%M%S')}"))
                if not os.listdir(os.path.dirname(src)):
                    os.rmdir(os.path.dirname(src))
            return 200, {'ok': True}
        if u.path == '/api/famfigma':                      # the Figma link she pastes in a prototype's Figma menu (part 3); kept beside its name and opening screen, '' removes it
            fam, url = str(body.get('fam') or ''), str(body.get('figma') or '').strip()[:300]
            if pk not in PROJECTS or not _re.match(r'^\d{4}-\d{2}-\d{2}_[A-Za-z0-9._-]+$', fam) or not os.path.isdir(os.path.join(PROJECTS[pk], 'outputs', fam)):
                return 400, {'error': 'bad prototype'}
            if url and not _re.match(r'^https://(www\.)?figma\.com/(design|file|proto|board|slides)/\S+$', url):
                return 400, {'error': 'not figma'}
            url = url.replace('https://figma.com/', 'https://www.figma.com/', 1)
            STATE[pk].setdefault('fams', {}).setdefault(fam, {})['figma'] = url
            save(pk)
            return 200, {'ok': True, 'figma': url}
        if u.path == '/api/famname':                       # Rename in a prototype chat's menu: the name in Cozeeclaw and the folder's name change together
            old, name = str(body.get('fam') or ''), ' '.join(str(body.get('name') or '').split())[:60]
            m, slug = _re.match(r'^(\d{4}-\d{2}-\d{2}_)(.+)$', old), slug_of(name)
            base = os.path.join(PROJECTS[pk], 'outputs')
            if not m or not slug or not os.path.isdir(os.path.join(base, old)):
                return 400, {'error': 'bad name'}
            if any(c.get('state') == 'working' for c in chats(pk)):
                return 409, {'error': 'busy'}                  # a chat may be writing into the folder right now
            new = m.group(1) + slug
            if new != old:
                if os.path.exists(os.path.join(base, new)):
                    return 409, {'error': 'taken'}
                os.rename(os.path.join(base, old), os.path.join(base, new))
            fams = STATE[pk].setdefault('fams', {})
            meta = fams.pop(old, {})
            meta['name'] = name
            for k in ('hash', 'figma'):                        # the screen it opens on, and its page in Figma
                if k in body:
                    meta[k] = str(body.get(k) or '')[:300]
            fams[new] = meta
            for c in chats(pk):
                if c.get('fam') == old:
                    c['fam'], c['title'], c['short'] = new, name, name.split()[0][:16]
                    if str(c.get('ctx') or '').startswith('outputs/' + old):
                        c['ctx'] = 'outputs/' + new + c['ctx'][len('outputs/' + old):]
            save(pk)
            return 200, {'ok': True, 'id': new, 'name': name}
        c = find(pk, body.get('id', ''))
        if not c:
            return 404, {'error': 'no such chat'}
        if u.path == '/api/update':
            if 'title' in body.get('fields', {}):
                c['auto'] = False                            # a name she typed (Rename in the chat's menu): never replaced by an automatic one
            c.update({k: v for k, v in body.get('fields', {}).items() if k in ('title', 'short', 'kind', 'shape', 'x', 'z', 'fam', 'ctx', 'away')})
            if 'model' in body.get('fields', {}):            # the model picked in the chat box, saved the moment she picks it (24 Nov 2026), not only with her next message
                c['model'] = body['fields']['model'] if body['fields']['model'] in MODELS else ''
            if isinstance(body.get('fields', {}).get('links'), list):      # the chat's shelf: the links she opened beside it (page part 18). Only web addresses, a short name each, the newest 60
                c['links'] = [{'t': str(l.get('t') or '')[:80], 'u': str(l.get('u'))[:2000], 'at': int(l.get('at') or 0)} for l in body['fields']['links'] if isinstance(l, dict) and str(l.get('u') or '').startswith(('http://', 'https://'))][-60:]      # away: when the chat was put away (its prototype then leaves the meadow), 0 or missing = not put away
        elif u.path == '/api/now':                           # Control+Enter with nothing typed (19 Nov 2026): the messages already waiting in line are handed to the working session now, read at its next step
            live, moved = LIVE_IN.get(c['id']), 0
            if live and live['open'] and live['proc'].poll() is None:
                keep = []
                for q in c.get('queue', []):
                    if isinstance(q, dict) or str(q).startswith(FRESH):      # one sent with Plan first / Deep research, or a Start fresh, keeps its place in line: those need a turn of their own
                        keep.append(q)
                        continue
                    try:
                        live['proc'].stdin.write(_user_line(q))
                        live['proc'].stdin.flush()
                        live['pending'].append(q)
                        moved += 1
                    except Exception:
                        keep.append(q)
                c['queue'] = keep
            return 200, {'ok': True, 'moved': moved}
        elif u.path == '/api/stop':
            STOPPED.add(c['id'])
            c['queue'] = []
            pr = PROCS.get(c['id'])
            if pr:
                pr.terminate()
        elif u.path == '/api/delete':
            chats(pk).remove(c)
            fam = str(c.get('fam') or '')
            if body.get('proto') and fam and trash_family(pk, fam):   # she chose "chat and prototype": its folder goes to the Mac's Trash (it can be put back from there), never erased
                for x in chats(pk):                                    # any other chat on that prototype becomes a free chat
                    if x.get('fam') == fam:
                        x.pop('fam', None); x.pop('ver', None); x.pop('ctx', None)
        elif u.path == '/api/fresh':
            if c['id'] in RUNNING or c.get('state') == 'working':
                return 409, {'error': 'busy'}
            if not c.get('session'):
                return 400, {'error': 'nothing to hand off'}
            c.setdefault('queue', []).append(FRESH + FRESH_PROMPT)
            RUNNING.add(c['id'])
            c['state'] = 'working'
            threading.Thread(target=run, args=(pk, c), daemon=True).start()
        elif u.path == '/api/send':
            text = (body.get('text') or '').strip()
            files = [f for f in (body.get('files') or []) if isinstance(f, dict) and str(f.get('path', '')).startswith(UPLOADS + os.sep) and os.path.isfile(f['path'])]
            if not text and not files:
                return 400, {'error': 'empty'}
            if c['title'] == 'New chat':
                name_it(c, text or 'Pictures')
            foc = lambda f: {'focus': [round(float(v), 4) for v in f['focus']]} if isinstance(f.get('focus'), list) and len(f['focus']) == 2 and all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in f['focus']) else {}      # where a comment's mark sits on its picture, so the chat's small square thumbnail is cut round the mark, not the middle (8 Dec 2026)
            c['msgs'].append([1, text, [{'name': f.get('name', ''), 'url': f.get('url', ''), 'kind': f.get('kind', 'file')} | foc(f) for f in files]] if files else [1, text])
            if files:      # pictures and files dropped into the chat: Claude is told where they are and to look at them
                text += ('\n' if '‹context›' in text else '\n\n‹context›\n') + f"She attached {len(files)} file{'s' if len(files) != 1 else ''} with this message. Open each one with the Read tool before you answer:\n" + '\n'.join('- ' + f['path'] for f in files)
            c.pop('ask', None)
            if 'model' in body:                                  # the model switch under the chat box: stays on this chat until she changes it
                c['model'] = body['model'] if body['model'] in MODELS else ''
            mode = body.get('mode') if body.get('mode') in MODE_RULES else ''
            live = LIVE_IN.get(c['id']) if body.get('now') else None      # Control+Enter while Claude is working: hand it over now instead of putting it in line. If nothing is running, or the reply has just finished, it goes in line like any other message.
            handed = False
            if live and live['open'] and live['proc'].poll() is None:
                try:
                    live['proc'].stdin.write(_user_line(text))
                    live['proc'].stdin.flush()
                    live['pending'].append(text)
                    handed = True
                except Exception:
                    handed = False
            if not handed:
                c.setdefault('queue', []).append({'text': text, 'mode': mode} if mode else text)
            if c['id'] not in RUNNING:
                RUNNING.add(c['id'])
                c['state'] = 'working'
                threading.Thread(target=run, args=(pk, c), daemon=True).start()
        else:
            return 404, {'error': 'unknown'}
        save(pk)
        return 200, {'ok': True}


def _api_get(self):
    code, out = api(self, 'GET', self.path, {})
    self._json(code, out)


UPLOADS = os.path.join(DATA, 'uploads')
os.makedirs(UPLOADS, exist_ok=True)


def _upload(self):
    '''A picture or file dropped into a chat is saved here so Claude can open it.'''
    import urllib.parse
    q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
    name = _re.sub(r'[^A-Za-z0-9._-]+', '-', os.path.basename(q.get('name', ['file'])[0]))[-80:].strip('.-') or 'file'
    n = int(self.headers.get('Content-Length') or 0)
    if n <= 0 or n > 300 * 1024 * 1024:
        return self._json(400, {'error': 'size'})
    path = os.path.join(UPLOADS, time.strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:6] + '-' + name)
    with open(path, 'wb') as f:
        while n > 0:
            chunk = self.rfile.read(min(n, 1 << 20))
            if not chunk:
                break
            f.write(chunk)
            n -= len(chunk)
    self._json(200, {'path': path, 'url': '/f' + urllib.parse.quote(path)})


def _api_post(self):
    origin = self.headers.get('Origin')      # only Cozeeclaw's own page may ask the helper to do things, never another web page
    if origin and origin not in (f'http://localhost:{PORT}', f'http://127.0.0.1:{PORT}'):
        return self._json(403, {'error': 'origin'})
    if self.path.startswith('/api/upload'):
        return _upload(self)
    try:
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
    except Exception:
        body = {}
    code, out = api(self, 'POST', self.path, body)
    self._json(code, out)


def _json(self, code, out):
    data = json.dumps(out).encode()
    self.send_response(code)
    self.send_header('Content-Type', 'application/json')
    self.send_header('Content-Length', str(len(data)))
    self.end_headers()
    self.wfile.write(data)


Handler._json = _json
Handler.do_POST = lambda self: _api_post(self) if self.path.startswith('/api/') else self.send_error(404)
_route = Handler.route
Handler.route = lambda self, head: _api_get(self) if self.path.startswith('/api/') else thumb(self) if self.path.startswith('/thumb?') else _route(self, head)


if __name__ == '__main__':
    class Server(http.server.ThreadingHTTPServer):
        request_queue_size = 256      # a prototype asks for dozens of files at once; the default line of 5 turned the rest away
        daemon_threads = True
    Server(('127.0.0.1', PORT), Handler).serve_forever()
