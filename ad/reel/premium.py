#!/usr/bin/env python3
"""danson. premium reel (v3): 29 s, 1080x1920, cut to the beat of "Niet zonder hoop".

Usage:  python3 ad/reel/premium.py <folder with the uploaded clips and photos> [--preview]
Output: ad/out/danson-reel-premium.mp4  (+ ad/out/danson-reel-premium-cover.jpg)

Everything is drawn here, frame by frame: stabilised footage, sub-pixel camera moves,
one colour grade for all shots, kinetic type, transitions on the beat, sound design.
"""
import glob, math, os, subprocess, sys, json
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

SRC = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else '.'
PREVIEW = '--preview' in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, '..', 'fonts')
OUT = os.path.join(HERE, '..', 'out')
TMP = os.path.join(OUT, 'premium_tmp')
os.makedirs(TMP, exist_ok=True)

W, H, FPS = 1080, 1920, 30
END = 29.0
NAVY = np.array([17, 22, 31], np.float32) / 255
TEAL = (77, 162, 175)
TEALF = np.array(TEAL, np.float32) / 255

# ---------------------------------------------------------------- music + beat grid
MUSIC_ID, MUSIC_IN, MUSIC_STOP = 'd9c7858f', 109.81, 136.93      # song stops dead at 136.93
BEATS_ABS = [109.81, 110.46, 111.08, 111.73, 112.41, 113.01, 113.66, 114.31, 114.96, 115.61, 116.26,
             116.91, 117.56, 118.19, 118.84, 119.49, 120.14, 120.77, 121.42, 122.07, 122.72, 123.34,
             123.99, 124.64, 125.29, 125.95, 126.57, 127.22, 127.87, 128.52, 129.15, 129.80, 130.45,
             131.10, 131.75, 132.38, 133.03, 133.68]
B = [b - MUSIC_IN for b in BEATS_ABS]
while B[-1] < END:
    B.append(B[-1] + 0.6475)
STOP = MUSIC_STOP - MUSIC_IN                                        # 27.12 s on the timeline


def beat(k):
    return B[k]


# ---------------------------------------------------------------- shot list
# kind, src id, src start (s), speed, beat in, beat out, motion, options
#   motion: (zoom0, zoom1, (panx0, pany0), (panx1, pany1), rot0, rot1)  pan in [-1, 1] of the free slack
SHOTS = [
    dict(kind='img', id='9eb595ba', b=(0, 4),  m=(1.00, 1.04, (0, 1), (0, -1), 0, 0)),             # facade, tilt up
    dict(kind='img', id='44903bda', b=(4, 6), m=(1.14, 1.04, (0, -0.2), (0, 0.1), 0, 0), gain=1.0, scrim=0.5),     # window, tree view
    dict(kind='vid', id='720e5d35', ss=15.2, sp=0.5, b=(6, 8), m=(1.12, 1.20, (0, 0.3), (0, -0.2), 0, 0)),
    dict(kind='vid', id='a08d38ab', ss=0.00, sp=0.25, b=(8, 10), m=(1.06, 1.14, (0, 0), (0.3, 0), 0, 0), tin='zoom'),
    dict(kind='vid', id='cbc5028b', ss=18.6, sp=0.4, b=(10, 12), m=(1.06, 1.12, (-0.3, 0), (0.3, 0), 0, 0)),
    dict(kind='vid', id='763b9b72', ss=0.45, sp=1.0, b=(12, 14), m=(1.06, 1.12, (0, 0), (0, 0), 0, 0)),
    dict(kind='img', id='a8f1a9e3', b=(14, 16), m=(1.04, 1.12, (0, 0.4), (0, 0.1), 0, 0)),
    dict(kind='vid', id='35e8797c', ss=0.30, sp=1.0, b=(16, 19), m=(1.12, 1.18, (0, 0), (0, 0), 0, 0), stab=True, tin='zoom'),
    dict(kind='vid', id='8b284aef', ss=7.00, sp=1.0, b=(19, 21), m=(1.12, 1.16, (0, 0), (0, 0), 0, 0), stab=True),
    dict(kind='vid', id='fba69f2c', ss=2.80, sp=0.4, b=(21, 23), m=(1.08, 1.14, (0, 0), (0, 0), 0, 0), stab=True),
    dict(kind='img', id='bfb32308', b=(23, 27), m=(1.42, 1.52, (1, 0.15), (1, -0.05), 0, 0),   # framed left of the tools on the floor/sill
         tin='flash', gain=1.16, scrim=0.0),
    dict(kind='img', id='cfe8eb21', b=(27, 31), m=(1.10, 1.02, (0.3, 0), (0.0, 0), 0, 0), tin='dissolve', gain=1.13, scrim=0.0),
    dict(kind='img', id='b8a4b3b8', b=(31, 33), m=(1.06, 1.14, (-0.5, 0), (0.5, 0), 0, 0)),
    dict(kind='ba', id='fc303718', b=(33, 37), tin='dissolve'),
    dict(kind='end', b=(37, None), tin='dissolve'),
]

# ---------------------------------------------------------------- titles
#   (label or None, [lines], beat in, beat out | time, style)
TITLES = [
    dict(label=None, lines=['Licht begint', 'bij het raam.'], t=(0.25, beat(6) - 0.15), size=112, weight=600, y=1110),
    dict(label='01', lines=['Op maat.'], t=(beat(8) + 0.05, beat(12) - 0.12), size=128, y=1150),
    dict(label='02', lines=['Geleverd.'], t=(beat(12) + 0.05, beat(16) - 0.12), size=128, y=1150),
    dict(label='03', lines=['Geplaatst.'], t=(beat(16) + 0.05, beat(23) - 0.5), size=128, y=1150),
    dict(label=None, lines=['Meer licht.'], t=(beat(23) + 0.35, beat(27) - 0.15), size=128, y=1150, dark=True),
    dict(label=None, lines=['Meer rust.'], t=(beat(27) + 0.25, beat(31) - 0.12), size=128, y=1150, dark=True),
    dict(label='PVC · ALUMINIUM · HOUT', lines=['Uw keuze.'], t=(beat(31) + 0.05, beat(33) - 0.1), size=128, y=1150),
]
X0 = 88                                                            # left margin, inside the Reels safe zone


def font(w, s):
    return ImageFont.truetype(os.path.join(FONTS, f'montserrat{w}.ttf'), s)


def find(prefix):
    m = glob.glob(os.path.join(SRC, prefix + '*'))
    if not m:
        sys.exit(f'not found: {prefix}*')
    return m[0]


# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_io(t):
    t = clamp(t); return t * t * (3 - 2 * t)


def ease_io5(t):
    t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10)


def ease_out_expo(t):
    t = clamp(t); return 1 if t >= 1 else 1 - 2 ** (-10 * t)


def ease_in_cubic(t):
    t = clamp(t); return t ** 3


def ease_out_back(t, s=1.9):
    t = clamp(t) - 1; return t * t * ((s + 1) * t + s) + 1


# ---------------------------------------------------------------- grade
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
R2 = ((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.48) / (H * 0.62)) ** 2
VIGNETTE = (1 - 0.22 * np.clip(R2, 0, 1.6) ** 1.25)[..., None].astype(np.float32)
SCRIM = np.clip((yy - 820) / (H - 820), 0, 1) ** 1.3 * 0.62          # under the titles
SCRIM = SCRIM[..., None].astype(np.float32)
rng = np.random.default_rng(7)
GRAIN = [cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.7) * 0.022 for _ in range(6)]
_curve_x = np.linspace(0, 1, 1024, dtype=np.float32)
_s = _curve_x * _curve_x * (3 - 2 * _curve_x)
CURVE = 0.025 + 0.955 * (0.62 * _curve_x + 0.38 * _s)                  # soft S, lifted (matte) blacks
CURVE = CURVE / (1 + 0.10 * CURVE) * 1.10                             # highlight roll-off


def grade(img, gain=1.0):
    """img float32 RGB 0..1 -> graded."""
    x = img * gain
    L = x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722
    # tame phone greens/yellows, overall a touch less colour
    g_dom = np.clip((x[..., 1] - np.maximum(x[..., 0], x[..., 2])) * 5, 0, 1)
    sat = (0.84 - 0.16 * g_dom)[..., None]
    x = L[..., None] + (x - L[..., None]) * sat
    x = np.clip(x, 0, 1)
    x = CURVE[(x * 1023).astype(np.int32)]
    L = (x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722)[..., None]
    x = x + np.array([-0.012, 0.004, 0.022], np.float32) * (1 - L) ** 2 \
          + np.array([0.022, 0.010, -0.012], np.float32) * L ** 2          # teal shadows, warm highlights
    # bloom on highlights
    hl = np.clip(L - 0.72, 0, 1)
    small = cv2.resize(hl, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), 9)
    x = x + 0.55 * cv2.resize(small, (W, H))[..., None] * np.array([1.0, 0.96, 0.9], np.float32)
    return x * VIGNETTE


def finish(x, i):
    L = (x[..., 0] * 0.3 + x[..., 1] * 0.6 + x[..., 2] * 0.1)
    g = GRAIN[i % len(GRAIN)] * (0.55 + 1.6 * L * (1 - L))
    x = x + g[..., None]
    return np.clip(x * 255 + 0.5, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- sources
def cover_size(sw, sh, margin):
    s = max(W / sw, H / sh) * margin
    return int(round(sw * s / 2) * 2), int(round(sh * s / 2) * 2)


def probe_size(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                          'stream=width,height:stream_side_data=rotation', '-of', 'json', path],
                         capture_output=True, text=True).stdout
    st = json.loads(out)['streams'][0]
    w, h = st['width'], st['height']
    rot = 0
    for sd in st.get('side_data_list', []):
        rot = sd.get('rotation', rot)
    return (h, w) if abs(int(rot)) % 180 == 90 else (w, h)


def decode(path, ss, sp, n, margin=1.25):
    sw, sh = probe_size(path)
    cw, ch = cover_size(sw, sh, margin)
    src_len = n / FPS * sp + 0.2
    cmd = ['ffmpeg', '-loglevel', 'error', '-ss', f'{ss:.3f}', '-t', f'{src_len:.3f}', '-i', path, '-an',
           '-vf', f'setpts=(PTS-STARTPTS)/{sp},fps={FPS},scale={cw}:{ch}:flags=lanczos',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, ch, cw, 3)
    if len(frames) < n:
        frames = np.concatenate([frames, np.repeat(frames[-1:], n - len(frames), 0)])
    return frames[:n]


def stabilise(frames, sigma=18):
    """Classic feature-track stabilisation. Returns per-frame 3x3 correction matrices."""
    n = len(frames); k = 0.25
    gray = [cv2.cvtColor(cv2.resize(f, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY) for f in frames]
    d = np.zeros((n, 3), np.float32)
    for i in range(1, n):
        p0 = cv2.goodFeaturesToTrack(gray[i - 1], 300, 0.01, 12)
        if p0 is None:
            continue
        p1, st, _ = cv2.calcOpticalFlowPyrLK(gray[i - 1], gray[i], p0, None)
        ok = st.ravel() == 1
        if ok.sum() < 8:
            continue
        m, _ = cv2.estimateAffinePartial2D(p0[ok], p1[ok])
        if m is None:
            continue
        d[i] = [m[0, 2] / k, m[1, 2] / k, math.atan2(m[1, 0], m[0, 0])]
    traj = np.cumsum(d, 0)
    r = int(sigma * 3); ker = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); ker /= ker.sum()
    pad = np.pad(traj, ((r, r), (0, 0)), mode='edge')
    smooth = np.stack([np.convolve(pad[:, j], ker, 'valid') for j in range(3)], 1)
    corr = smooth - traj
    h, w = frames.shape[1:3]
    corr[:, 0] = np.clip(corr[:, 0], -0.045 * w, 0.045 * w)       # never chase a deliberate pan
    corr[:, 1] = np.clip(corr[:, 1], -0.045 * h, 0.045 * h)
    corr[:, 2] = np.clip(corr[:, 2], -0.02, 0.02)
    mats = []
    for dx, dy, da in corr:
        c, s = math.cos(da), math.sin(da)
        T = np.array([[c, -s, dx], [s, c, dy], [0, 0, 1]], np.float32)
        C = np.array([[1, 0, w / 2], [0, 1, h / 2], [0, 0, 1]], np.float32)
        Ci = np.array([[1, 0, -w / 2], [0, 1, -h / 2], [0, 0, 1]], np.float32)
        mats.append(C @ T @ Ci)   # rotate about centre, then shift
    return mats


def load_image(path, margin=1.3):
    im = ImageOps.exif_transpose(Image.open(path)).convert('RGB')
    cw, ch = cover_size(im.width, im.height, margin)
    return np.asarray(im.resize((cw, ch), Image.LANCZOS))


class Shot:
    def __init__(self, cfg):
        self.c = cfg
        self.t0 = beat(cfg['b'][0])
        self.t1 = beat(cfg['b'][1]) if cfg['b'][1] is not None else END
        self.n = int(round((self.t1 - self.t0) * FPS)) + 12        # handles for dissolves
        self.frames = None; self.stab = None; self.gain = 1.0; self.soft = False

    def load(self):
        c = self.c
        if c['kind'] == 'vid':
            self.soft = min(probe_size(find(c['id']))) < 1000          # 720p phone/Instories clips
            self.frames = decode(find(c['id']), c['ss'], c['sp'], self.n)
            if c.get('stab'):
                self.stab = stabilise(self.frames)
        elif c['kind'] == 'img':
            self.frames = load_image(find(c['id']))[None]
        if self.frames is not None:
            f = self.frames[len(self.frames) // 2].astype(np.float32) / 255
            lum = float((f[..., 0] * .2126 + f[..., 1] * .7152 + f[..., 2] * .0722).mean())
            self.gain = self.c.get('gain') or clamp((0.50 / max(lum, 1e-3)) ** 0.45, 0.85, 1.22)

    def free(self):
        self.frames = None; self.stab = None

    def render(self, t):
        """t = timeline seconds. Returns float32 RGB frame (graded)."""
        lt = t - self.t0; dur = self.t1 - self.t0
        c = self.c
        if c['kind'] == 'ba':
            return render_before_after(lt, dur)
        if c['kind'] == 'end':
            return render_end(lt, dur)
        idx = min(len(self.frames) - 1, max(0, int(round(lt * FPS))))
        src = self.frames[idx if len(self.frames) > 1 else 0]
        sh, sw = src.shape[:2]
        z0, z1, p0, p1, r0, r1 = c['m']
        k = ease_io5(lt / dur) if c['kind'] == 'img' else ease_io(lt / dur) * 0.6 + 0.4 * clamp(lt / dur)
        z = z0 + (z1 - z0) * k
        base = max(W / sw, H / sh)
        s = base * z
        slx, sly = max(0, (sw * s - W) / 2), max(0, (sh * s - H) / 2)
        px = (p0[0] + (p1[0] - p0[0]) * k) * slx
        py = (p0[1] + (p1[1] - p0[1]) * k) * sly
        rot = math.radians(r0 + (r1 - r0) * k)
        cs, sn = math.cos(rot) * s, math.sin(rot) * s
        M = np.array([[cs, -sn, W / 2 + px - (cs * sw / 2 - sn * sh / 2)],
                      [sn, cs, H / 2 + py - (sn * sw / 2 + cs * sh / 2)],
                      [0, 0, 1]], np.float32)
        if self.stab is not None:
            M = M @ self.stab[min(idx, len(self.stab) - 1)]
        out = cv2.warpAffine(src, M[:2], (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        f = out.astype(np.float32) / 255
        if self.soft:                                                  # 720p sources: a little crispness
            bl = cv2.GaussianBlur(f, (0, 0), 1.4); f = np.clip(f + 0.45 * (f - bl), 0, 1)
        return grade(f, self.gain)


# ---------------------------------------------------------------- before / after
_BA = {}


def ba_assets():
    if _BA:
        return _BA
    shot = Image.open(find('fc303718')).convert('RGB')
    s = shot.width / 920.0                          # the story screenshot is 920 pt wide
    # same rectangle in both halves, clear of the app buttons and the round logo
    y0, y1, rx0, rx1 = 720, 1255, 60, 385
    voor = shot.crop((int((0 + rx0) * s), int(y0 * s), int((0 + rx1) * s), int(y1 * s)))
    na = shot.crop((int((466 + rx0) * s), int(y0 * s), int((466 + rx1) * s), int(y1 * s)))
    cw = 760; chh = int(round(voor.height * cw / voor.width))
    def prep(im):
        im = im.resize((cw, chh), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 60, 2))
        return np.asarray(im).astype(np.float32) / 255
    _BA['voor'], _BA['na'] = prep(voor), prep(na)
    bg = na.resize((W, int(na.height * W / na.width)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))
    bg = ImageOps.fit(bg, (W, H))
    _BA['bg'] = np.asarray(bg).astype(np.float32) / 255
    _BA['size'] = (cw, chh)
    mask = Image.new('L', (cw, chh), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, cw - 1, chh - 1), 22, fill=255)
    _BA['mask'] = (np.asarray(mask).astype(np.float32) / 255)[..., None]
    sh = Image.new('L', (cw + 160, chh + 160), 0)
    ImageDraw.Draw(sh).rounded_rectangle((80, 100, 80 + cw, 100 + chh), 22, fill=200)
    _BA['shadow'] = (np.asarray(sh.filter(ImageFilter.GaussianBlur(34))).astype(np.float32) / 255)[..., None]
    return _BA


def paste(dst, src, x, y, alpha):
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]; a = alpha[y0 - y:y1 - y, x0 - x:x1 - x]
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - a) + s * a


def render_before_after(lt, dur):
    A = ba_assets()
    bg = A['bg'] * 0.35 + NAVY * 0.65 * 0.9
    frame = bg.copy()
    cw, chh = A['size']
    k_in = ease_out_expo(lt / 0.7)
    z = 0.94 + 0.06 * k_in + 0.025 * lt / dur
    # slider: right edge -> left edge, NA revealed right of the line
    k = ease_io5((lt - 0.45) / 1.25)
    sx = int(round(cw * (1 - k)))
    card = A['voor'].copy()
    card[:, sx:] = A['na'][:, sx:]
    if 0 < sx < cw:
        card[:, max(0, sx - 2):sx + 2] = TEALF
    zw, zh = int(cw * z), int(chh * z)
    card_z = cv2.resize(card, (zw, zh), interpolation=cv2.INTER_CUBIC)
    mask = cv2.resize(A['mask'][..., 0], (zw, zh))[..., None] * k_in
    shadow = cv2.resize(A['shadow'][..., 0], (int((cw + 160) * z), int((chh + 160) * z)))[..., None] * 0.7 * k_in
    cx, cy = W // 2, 300 + chh // 2
    paste(frame, np.zeros((shadow.shape[0], shadow.shape[1], 3), np.float32), cx - shadow.shape[1] // 2, cy - shadow.shape[0] // 2 + 10, shadow)
    paste(frame, card_z, cx - zw // 2, cy - zh // 2, mask)
    frame = grade(frame, 1.0) * 0.98 + 0.02
    # handle + chips + caption (PIL)
    layer = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(layer)
    left, top = cx - zw // 2, cy - zh // 2
    if 0 < sx < cw:
        hx = left + int(sx * z); hy = cy
        d.ellipse((hx - 38, hy - 38, hx + 38, hy + 38), fill=(255, 255, 255, 240))
        d.polygon([(hx - 8, hy - 12), (hx - 22, hy), (hx - 8, hy + 12)], fill=TEAL + (255,))
        d.polygon([(hx + 8, hy - 12), (hx + 22, hy), (hx + 8, hy + 12)], fill=TEAL + (255,))
    fl = font(700, 30)
    a_v = int(255 * k_in * (1 - clamp((k - 0.55) / 0.25)))
    if a_v > 0:
        d.rounded_rectangle((left + 24, top + 24, left + 24 + d.textlength('VOOR', font=fl) + 36, top + 78), 6, fill=(15, 15, 15, a_v))
        d.text((left + 42, top + 33), 'VOOR', font=fl, fill=(255, 255, 255, a_v))
    a_n = int(255 * clamp((k - 0.6) / 0.25))
    if a_n > 0:
        nw = d.textlength('NA', font=fl) + 36
        d.rounded_rectangle((left + zw - 24 - nw, top + 24, left + zw - 24, top + 78), 6, fill=TEAL + (a_n,))
        d.text((left + zw - 24 - nw + 18, top + 33), 'NA', font=fl, fill=(255, 255, 255, a_n))
    a_c = clamp((lt - 1.45) / 0.5)
    if a_c > 0:
        yc = top + zh + 54 + int(16 * (1 - ease_out_expo(a_c)))
        al = int(255 * a_c)
        f1, f2 = font(700, 34), font(600, 30)
        t1 = 'ZWARTE ALUMINIUM PROFIELEN'
        draw_spaced(d, (W - spaced_len(d, t1, f1, 3)) / 2, yc, t1, f1, (255, 255, 255, al), 3)
        lab, val = 'SYSTEEM  ', 'ALUPROF MB-79N'
        wl, wv = spaced_len(d, lab, f2, 3), spaced_len(d, val, f2, 3)
        x = (W - wl - wv) / 2
        draw_spaced(d, x, yc + 56, lab, f2, TEAL + (al,), 3)
        draw_spaced(d, x + wl, yc + 56, val, f2, (255, 255, 255, al), 3)
        t3 = 'ANTWERPEN'
        draw_spaced(d, (W - spaced_len(d, t3, font(400, 28), 8)) / 2, yc + 108, t3, font(400, 28), (170, 178, 190, al), 8)
    return over(frame, layer)


# ---------------------------------------------------------------- end card
def render_end(lt, dur):
    # deep navy with a slow teal glow
    gx = W * (0.35 + 0.15 * math.sin(lt * 0.6)); gy = H * (0.42 + 0.04 * math.cos(lt * 0.5))
    glow = np.exp(-(((xx - gx) / 520) ** 2 + ((yy - gy) / 700) ** 2))[..., None]
    frame = NAVY + glow * (TEALF - NAVY) * 0.16
    frame = frame * (0.85 + 0.15 * VIGNETTE)
    layer = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(layer)
    # logo: letters rise from a mask, teal dot drops on the beat
    f = font(700, 176)
    word = 'danson'
    total = d.textlength(word + '.', font=f)
    x = (W - total) / 2; base_y = 700
    band = Image.new('RGBA', (W, 240)); bd = ImageDraw.Draw(band)
    for i, ch in enumerate(word):
        p = ease_out_expo((lt - 0.02 - i * 0.045) / 0.75)
        off = (1 - p) * 230
        bd.text((x, 10 + off), ch, font=f, fill=(250, 250, 250, int(255 * clamp(p * 2))))
        x += d.textlength(ch, font=f)
    layer.alpha_composite(band, (0, base_y))
    pd = clamp((lt - 0.42) / 0.5)
    if pd > 0:
        dy = (1 - ease_out_back(pd, 2.4)) * -160
        d.text((x, base_y + 10 + dy), '.', font=f, fill=TEAL + (int(255 * clamp(pd * 3)),))
    # subline
    a = clamp((lt - 0.8) / 0.6)
    if a > 0:
        sp = 22 - 12 * ease_out_expo(a)
        t = 'RAMEN & DEUREN'; fs = font(600, 34)
        draw_spaced(d, (W - spaced_len(d, t, fs, sp)) / 2, 935, t, fs, TEAL + (int(255 * a),), sp)
    a = clamp((lt - 1.35) / 0.6)
    if a > 0:
        t = 'Van opmeting tot plaatsing.'; fs = font(400, 40)
        d.text(((W - d.textlength(t, font=fs)) / 2, 1030 + 14 * (1 - ease_out_expo(a))), t, font=fs,
               fill=(225, 230, 236, int(230 * a)))
    a = clamp((lt - 1.9) / 0.55)
    if a > 0:
        fb = font(600, 40); label = 'Plan uw gratis opmeting'
        bw = d.textlength(label, font=fb) + 130
        cur = bw * ease_out_expo(a)
        d.rounded_rectangle(((W - cur) / 2, 1170, (W + cur) / 2, 1286), 58, fill=TEAL + (255,))
        la = clamp((lt - 2.15) / 0.4)
        d.text(((W - d.textlength(label, font=fb)) / 2, 1205), label, font=fb, fill=(255, 255, 255, int(255 * la)))
    a = clamp((lt - 2.5) / 0.6)
    if a > 0:
        t = 'danson.be'; fs = font(600, 42)
        d.text(((W - d.textlength(t, font=fs)) / 2, 1345), t, font=fs, fill=(205, 210, 218, int(255 * a)))
    return over(frame, layer)


# ---------------------------------------------------------------- type helpers
def spaced_len(d, txt, f, sp):
    return sum(d.textlength(c, font=f) for c in txt) + sp * (len(txt) - 1)


def draw_spaced(d, x, y, txt, f, fill, sp):
    for c in txt:
        d.text((x, y), c, font=f, fill=fill); x += d.textlength(c, font=f) + sp


def over(frame, layer):
    a = np.asarray(layer).astype(np.float32) / 255
    al = a[..., 3:4]
    return frame * (1 - al) + a[..., :3] * al


def title_layer(t):
    """Kinetic type: each word rises out of a mask; the full stop is teal and pops."""
    layer = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(layer)
    vis = 0.0
    for T in TITLES:
        t_in, t_out = T['t']
        if not (t_in - 0.05 <= t <= t_out + 0.6):
            continue
        size = T['size']; f = font(T.get('weight', 700), size)
        lh = int(size * 1.12)
        q = ease_in_cubic((t - t_out) / 0.38)            # exit progress
        vis = max(vis, clamp((t - t_in) / 0.3) * (1 - q))
        y = T['y'] - (len(T['lines']) - 1) * lh
        if T['label']:
            fl = font(700, 30)
            a = clamp((t - t_in) / 0.35) * (1 - q)
            draw_spaced(d, X0 + 4, y - 58 - 30 * q, T['label'], fl, TEAL + (int(255 * a),), 6)
            bar = 46 * ease_out_expo((t - t_in) / 0.5) * (1 - q)
        wi = 0
        ink = (17, 22, 31, 255) if T.get('dark') else (250, 250, 250, 255)
        for li, line in enumerate(T['lines']):
            band = Image.new('RGBA', (W, lh + 20)); bd = ImageDraw.Draw(band)
            x = X0
            words = line.split(' ')
            for w_i, word in enumerate(words):
                p = ease_out_expo((t - t_in - wi * 0.07) / 0.7)
                off = (1 - p) * (lh + 10) - q * (lh + 10)
                body, dot = (word[:-1], word[-1]) if word[-1] in '.' else (word, '')
                bd.text((x, 4 + off), body, font=f, fill=ink)
                x += d.textlength(body, font=f)
                if dot:
                    pd = ease_out_back((t - t_in - wi * 0.07 - 0.32) / 0.45, 2.2)
                    if pd > 0:
                        bd.text((x, 4 + off + (1 - pd) * 40), dot, font=f, fill=TEAL + (int(255 * clamp(pd * 2)),))
                    x += d.textlength(dot, font=f)
                x += d.textlength(' ', font=f); wi += 1
            # soft shadow for legibility on bright frames
            sh = Image.new('RGBA', band.size, (255, 255, 255, 0) if T.get('dark') else (0, 0, 0, 0))
            k_sh = 0.30 if T.get('dark') else 0.42
            sh.putalpha(band.getchannel('A').point(lambda v: int(v * k_sh)))
            sh = sh.filter(ImageFilter.GaussianBlur(18))
            layer.alpha_composite(sh, (0, y + li * lh + 6))
            layer.alpha_composite(band, (0, y + li * lh))
    return layer, vis


# ---------------------------------------------------------------- transitions
def zoom_blur(f, amount):
    if amount <= 0.01:
        return f
    acc = np.zeros_like(f); n = 7
    for i in range(n):
        s = 1 + amount * 0.09 * i / (n - 1)
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, s)
        acc += cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return acc / n


def light_leak(t_rel):
    """Warm flare peaking on the cut; t_rel = t - cut."""
    a = math.exp(-((t_rel - 0.02) / 0.16) ** 2)
    if a < 0.01:
        return None, 0
    cx = W * (0.2 + 0.6 * clamp((t_rel + 0.3) / 0.8)); cy = H * 0.35
    g = np.exp(-(((xx - cx) / 700) ** 2 + ((yy - cy) / 1200) ** 2))[..., None]
    return g * np.array([1.0, 0.86, 0.68], np.float32), a


# ---------------------------------------------------------------- main render
def render_video(path, t_range=None):
    shots = [Shot(c) for c in SHOTS]
    n_frames = int(round(END * FPS))
    frames_idx = range(n_frames) if t_range is None else [int(round(t * FPS)) for t in t_range]
    ff = None
    if t_range is None:
        ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                               '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow',
                               '-crf', '15', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
                               '-color_trc', 'bt709', path], stdin=subprocess.PIPE)
    DIS = 0.42
    stills = []
    for fi in frames_idx:
        t = fi / FPS
        # active shot = last one that has started
        cur = max(i for i, s in enumerate(shots) if s.t0 <= t + 1e-6)
        S = shots[cur]
        need = {cur}
        tin = S.c.get('tin', 'cut')
        prev = shots[cur - 1] if cur > 0 else None
        if prev is not None and tin == 'dissolve' and t - S.t0 < DIS / 2:
            need.add(cur - 1)
        nxt = shots[cur + 1] if cur + 1 < len(shots) else None
        if nxt is not None and nxt.c.get('tin') == 'dissolve' and nxt.t0 - t < DIS / 2:
            need.add(cur + 1)
        for i, s in enumerate(shots):
            if i in need and s.frames is None and s.c['kind'] in ('vid', 'img'):
                s.load()
            if i not in need and i < cur - 1:
                s.free()
        f = S.render(t)
        # dissolves straddle the cut
        if nxt is not None and nxt.c.get('tin') == 'dissolve' and nxt.t0 - t < DIS / 2:
            k = ease_io(0.5 - (nxt.t0 - t) / DIS)
            f = f * (1 - k) + nxt.render(t) * k
        if prev is not None and tin == 'dissolve' and t - S.t0 < DIS / 2:
            k = ease_io(0.5 + (t - S.t0) / DIS)
            f = prev.render(t) * (1 - k) + f * k
        # zoom-blur punch on the beat
        if tin == 'zoom' and t - S.t0 < 0.2:
            f = zoom_blur(f, 1 - (t - S.t0) / 0.2)
        if nxt is not None and nxt.c.get('tin') == 'zoom' and nxt.t0 - t < 0.17:
            f = zoom_blur(f, 1 - (nxt.t0 - t) / 0.17)
        # flash into the reveal
        for s in shots:
            if s.c.get('tin') == 'flash':
                g, a = light_leak(t - s.t0)
                if g is not None:
                    f = f + g * a * 0.55 + a * 0.16
        # scrim + titles
        layer, vis = title_layer(t)
        if vis > 0:
            f = f * (1 - SCRIM * vis * S.c.get('scrim', 1.0))
        f = over(f, layer)
        if t < 0.25:
            f = f * ease_io(t / 0.25)
        out = finish(f, fi)
        if ff:
            ff.stdin.write(out.tobytes())
            if fi % 60 == 0:
                print(f'  frame {fi}/{n_frames}', flush=True)
        else:
            stills.append(out)
    if ff:
        ff.stdin.close(); ff.wait()
    return stills


# ---------------------------------------------------------------- sound
SR = 48000


def synth_sfx(path):
    n = int(END * SR); y = np.zeros(n, np.float32)
    rng = np.random.default_rng(3)
    def add(sig, t):
        i = int(t * SR); y[i:i + len(sig)] += sig[:max(0, n - i)]
    def lp_noise(dur, fc):
        x = rng.normal(0, 1, int(dur * SR)).astype(np.float32)
        a = math.exp(-2 * math.pi * fc / SR); out = np.empty_like(x); acc = 0.0
        for i in range(len(x)):
            acc = (1 - a) * x[i] + a * acc; out[i] = acc
        return out / (np.abs(out).max() + 1e-6)
    tt = lambda d: np.arange(int(d * SR)) / SR
    # whoosh on the zoom cuts
    for s in SHOTS:
        if s.get('tin') == 'zoom':
            d = 0.45; x = lp_noise(d, 2500); env = np.sin(np.pi * np.clip(tt(d) / d, 0, 1)) ** 2
            add(0.22 * x * env, beat(s['b'][0]) - 0.28)
    # riser into the reveal + impact
    t_rev = beat(23)
    d = 1.9; x = lp_noise(d, 5000); u = tt(d) / d
    add((0.20 * x * u ** 2.5 + 0.05 * np.sin(2 * np.pi * (200 + 900 * u ** 2) * tt(d)) * u ** 3).astype(np.float32), t_rev - d)
    d = 1.4; u = tt(d)
    boom = 0.55 * np.sin(2 * np.pi * (42 + 60 * np.exp(-u * 14)) * u) * np.exp(-u * 3.2)
    add((boom + 0.12 * lp_noise(d, 900) * np.exp(-u * 7)).astype(np.float32), t_rev)
    # soft ticks when a full stop pops
    for T in TITLES:
        if T['lines'][-1].endswith('.'):
            d = 0.12; u = tt(d)
            add((0.05 * np.sin(2 * np.pi * 1850 * u) * np.exp(-u * 45)).astype(np.float32), T['t'][0] + 0.45)
    # logo: low hit + shimmer on the dot
    t_logo = beat(37)
    d = 2.2; u = tt(d)
    add((0.45 * np.sin(2 * np.pi * (40 + 40 * np.exp(-u * 10)) * u) * np.exp(-u * 2.2)).astype(np.float32), t_logo)
    sh = sum(np.sin(2 * np.pi * f0 * u) / (j + 1) for j, f0 in enumerate([1318, 1975, 2637, 3951]))
    add((0.035 * sh * np.exp(-u * 2.8)).astype(np.float32), t_logo + 0.55)
    y = np.clip(y, -1, 1)
    b = (y * 32000).astype('<i2').tobytes()
    import wave
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(b)


def build_audio(path):
    sfx = f'{TMP}/sfx.wav'; synth_sfx(sfx)
    song = find(MUSIC_ID)
    stop = STOP
    fc = (f"[0:a]atrim=start={MUSIC_IN}:end={MUSIC_STOP},asetpts=PTS-STARTPTS,afade=in:st=0:d=0.06,"
          f"afade=out:st={stop - 0.05:.3f}:d=0.05,apad=whole_dur={END}[m];"
          f"[0:a]atrim=start={MUSIC_STOP - 0.45}:end={MUSIC_STOP},asetpts=PTS-STARTPTS,apad=pad_dur=2.6,"
          f"aecho=0.8:0.88:120|260|430|690|980:0.55|0.42|0.32|0.22|0.14,afade=in:st=0:d=0.05,"
          f"afade=out:st=0.6:d=1.9,volume=0.55,adelay={int((stop - 0.45) * 1000)}|{int((stop - 0.45) * 1000)}[tail];"
          f"[1:a]aformat=channel_layouts=stereo,volume=1.0[s];"
          f"[m][tail][s]amix=inputs=3:normalize=0:duration=first,atrim=0:{END},"
          f"loudnorm=I=-14:TP=-1.2:LRA=9[a]")
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', song, '-i', sfx, '-filter_complex', fc,
                    '-map', '[a]', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s16le', path], check=True)


def main():
    if PREVIEW:
        ts = [1.4, 3.2, 4.5, 5.6, 7.0, 8.6, 9.6, 11.0, 12.8, 14.2, 15.4, 16.6, 18.5, 20.6, 22.2, 23.0, 25.0, 27.5]
        stills = render_video(None, ts)
        sheet = np.concatenate([cv2.resize(s, (270, 480), interpolation=cv2.INTER_AREA) for s in stills], 1)
        Image.fromarray(sheet).save(f'{TMP}/preview.png'); print('preview:', f'{TMP}/preview.png'); return
    vid = f'{TMP}/video.mp4'; aud = f'{TMP}/audio.wav'
    print('audio...'); build_audio(aud)
    print('video...'); render_video(vid)
    final = os.path.join(OUT, 'danson-reel-premium.mp4')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', vid, '-i', aud, '-map', '0:v', '-map', '1:a',
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '16M', '-bufsize', '32M',
                    '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                    '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-t', str(END), final], check=True)
    # cover image for the Reel
    cover = render_video(None, [1.6])[0]
    Image.fromarray(cover).save(os.path.join(OUT, 'danson-reel-premium-cover.jpg'), quality=94)
    print('done:', final)


if __name__ == '__main__':
    main()
