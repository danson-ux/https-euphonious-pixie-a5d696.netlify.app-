#!/usr/bin/env python3
"""Danson reel v2: 28 s, 9:16. On-site video + finished-project photos + before/after.

Usage: python3 ad/reel/build_v2.py <folder with the uploaded clips and photos>
Output: ad/out/danson-reel-28s-v2.mp4
"""
import glob, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC = sys.argv[1] if len(sys.argv) > 1 else '.'
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, '..', 'fonts')
OUT = os.path.join(HERE, '..', 'out')
TMP = os.path.join(OUT, 'v2_tmp')
os.makedirs(TMP, exist_ok=True)
W, H, FPS, END = 1080, 1920, 30, 28.0

NAVY = (17, 22, 31)
TEAL = (77, 162, 175)        # sampled from the danson. Instagram story
WHITE = (250, 250, 250)

# ('vid', file prefix, source start, source length, speed) | ('img', prefix, duration, 'push'|'tilt') | ('ba', duration)
SHOTS = [
    ('img', '9eb595ba', 2.5, 'tilt'),          # black aluminium facade, camera tilts up
    ('vid', 'a08d38ab', 0.0, 0.50, 0.25),      # Salamander label, slow motion
    ('img', 'a8f1a9e3', 2.0, 'push'),          # frames delivered on the street
    ('vid', '35e8797c', 0.3, 3.00, 1.00),      # installer, danson. shirt
    ('vid', '8b284aef', 7.0, 2.00, 1.00),      # sealing
    ('vid', '3ba5e51f', 0.3, 0.50, 1 / 3),     # level, slow motion
    ('img', 'bfb32308', 2.0, 'push'),          # finished: big window
    ('img', 'cfe8eb21', 2.0, 'push'),          # finished: calm room
    ('img', 'b8a4b3b8', 2.0, 'push'),          # black window in brick
    ('ba', 3.5),                               # before / after, Antwerpen
]
BA_SRC = 'fc303718'                            # story screenshot with the VOOR/NA image
MUSIC = ('d9c7858f', 0.0)

LINES = [  # (text, start, end) on the timeline
    ('Elk detail telt.', 0.5, 2.4),
    ('Vandaag geleverd.', 4.6, 6.4),
    ('Vakkundig geplaatst.', 7.0, 9.4),
    ('Meer licht.', 13.2, 14.9),
    ('Meer rust.', 15.2, 16.9),
    ('PVC · aluminium · hout', 17.2, 18.9),
]

GRADE = ("eq=contrast=1.08:saturation=0.85:brightness=-0.02:gamma=0.98,"
         "colorbalance=rs=-0.03:bs=0.04:rh=0.03:bh=-0.02,"
         "vignette=angle=PI/5,noise=alls=4:allf=t")
ENC = ['-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-pix_fmt', 'yuv420p']


def run(cmd):
    subprocess.run(cmd, check=True)


def mont(w, size):
    return ImageFont.truetype(os.path.join(FONTS, f'montserrat{w}.ttf'), size)


def find(prefix):
    m = glob.glob(os.path.join(SRC, prefix + '*'))
    if not m:
        sys.exit(f'not found: {prefix}*')
    return m[0]


def centered(d, y, txt, f, fill, spacing=0):
    if spacing:
        widths = [d.textlength(c, font=f) for c in txt]
        x = (W - (sum(widths) + spacing * (len(txt) - 1))) / 2
        for c, cw in zip(txt, widths):
            d.text((x, y), c, font=f, fill=fill); x += cw + spacing
    else:
        d.text(((W - d.textlength(txt, font=f)) / 2, y), txt, font=f, fill=fill)


def title_png(path, txt):
    img = Image.new('RGBA', (W, 240), (0, 0, 0, 0))
    f = mont(600, 60)
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    centered(ImageDraw.Draw(sh), 100, txt, f, (0, 0, 0, 180))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(img)
    d.rectangle(((W - 64) / 2, 66, (W + 64) / 2, 71), fill=TEAL + (255,))   # brand accent bar
    centered(d, 100, txt, f, WHITE + (255,))
    img.save(path)


def before_after(dur):
    """Frames drawn in Python: split image, NA side wiped in, project caption below."""
    shot = Image.open(find(BA_SRC)).convert('RGB')
    s = shot.width / 920                                   # screenshot is 920 pt wide
    crop = shot.crop((0, int(720 * s), shot.width, int(1260 * s)))   # below the app buttons
    iw = W; ih = round(crop.height * W / crop.width)
    crop = crop.resize((iw, ih), Image.LANCZOS)
    mid = round(459 / 920 * iw)                           # the divider in the original
    voor, na = crop.crop((0, 0, mid, ih)), crop.crop((mid, 0, iw, ih))
    top = 560
    fl, fs = mont(700, 30), mont(600, 34)
    fdir = os.path.join(TMP, 'ba'); os.makedirs(fdir, exist_ok=True)
    n = round(dur * FPS)
    for i in range(n):
        t = i / FPS
        img = Image.new('RGB', (W, H), NAVY)
        z = 1 + 0.035 * t / dur
        frame = Image.new('RGB', (iw, ih), NAVY)
        frame.paste(voor, (0, 0))
        k = min(1, max(0, (t - 0.5) / 0.9)); k = k * k * (3 - 2 * k)
        wpx = round((iw - mid) * k)
        if wpx > 0:
            frame.paste(na.crop((0, 0, wpx, ih)), (mid, 0))
        d = ImageDraw.Draw(frame)
        d.rectangle((mid + wpx - 3, 0, mid + wpx + 3, ih), fill=TEAL)
        fz = frame.resize((round(iw * z), round(ih * z)), Image.BICUBIC)
        img.paste(fz, ((W - fz.width) // 2, top - (fz.height - ih) // 2))
        d = ImageDraw.Draw(img)
        # chips
        d.rectangle((24, top + 24, 24 + d.textlength('VOOR', font=fl) + 32, top + 74), fill=(20, 20, 20))
        d.text((40, top + 32), 'VOOR', font=fl, fill=WHITE)
        if k > 0.95:
            nw = d.textlength('NA', font=fl) + 32
            d.rectangle((W - 24 - nw, top + 24, W - 24, top + 74), fill=TEAL)
            d.text((W - 24 - nw + 16, top + 32), 'NA', font=fl, fill=WHITE)
        # caption fades in
        a = min(1, max(0, (t - 1.5) / 0.6))
        if a > 0:
            cap = Image.new('RGBA', (W, 300), (0, 0, 0, 0)); c = ImageDraw.Draw(cap)
            centered(c, 20, 'ZWARTE ALUMINIUM PROFIELEN', fs, WHITE + (255,), spacing=2)
            x0 = (W - c.textlength('SYSTEEM: ALUPROF MB-79N', font=fs)) / 2
            c.text((x0, 80), 'SYSTEEM:', font=fs, fill=TEAL + (255,))
            c.text((x0 + c.textlength('SYSTEEM: ', font=fs), 80), 'ALUPROF MB-79N', font=fs, fill=WHITE + (255,))
            centered(c, 140, 'ANTWERPEN', mont(400, 30), (170, 178, 190, 255), spacing=6)
            cap.putalpha(cap.getchannel('A').point(lambda v: int(v * a)))
            img.paste(cap, (0, top + ih + 60), cap)
        img.save(f'{fdir}/{i:04d}.png')
    out = f'{TMP}/ba.mp4'
    run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', f'{fdir}/%04d.png',
         '-vf', 'noise=alls=3:allf=t,fade=out:st=%.2f:d=0.35' % (dur - 0.35), *ENC, out])
    return out


def end_card(dur):
    layers = []
    a = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(a)
    f = mont(700, 165)
    tw = d.textlength('danson', font=f) + d.textlength('.', font=f)
    x = (W - tw) / 2
    d.text((x, 690), 'danson', font=f, fill=WHITE)
    d.text((x + d.textlength('danson', font=f), 690), '.', font=f, fill=TEAL)
    centered(d, 905, 'RAMEN & DEUREN', mont(600, 34), TEAL, spacing=9)
    layers.append(a)
    b = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(b)
    fb = mont(600, 38); label = 'Plan uw gratis opmeting'
    bw = d.textlength(label, font=fb) + 120
    d.rounded_rectangle(((W - bw) / 2, 1140, (W + bw) / 2, 1250), radius=55, fill=TEAL)
    centered(d, 1172, label, fb, WHITE)
    layers.append(b)
    c = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(c)
    centered(d, 1660, 'danson.be', mont(400, 40), (200, 205, 212))
    layers.append(c)
    for i, l in enumerate(layers):
        l.save(f'{TMP}/end{i}.png')
    out = f'{TMP}/end.mp4'
    run(['ffmpeg', '-loglevel', 'error', '-y',
         '-f', 'lavfi', '-i', 'color=c=0x%02x%02x%02x:s=%dx%d:r=%d:d=%.3f' % (*NAVY, W, H, FPS, dur),
         *sum([['-loop', '1', '-i', f'{TMP}/end{i}.png'] for i in range(3)], []),
         '-filter_complex',
         "[1]format=rgba,fade=in:st=0.4:d=0.9:alpha=1[a];[2]format=rgba,fade=in:st=1.4:d=0.7:alpha=1[b];"
         "[3]format=rgba,fade=in:st=1.9:d=0.7:alpha=1[c];"
         "[0][a]overlay=shortest=1[x];[x][b]overlay=shortest=1[y];[y][c]overlay=shortest=1,"
         f"noise=alls=3:allf=t,fade=in:st=0:d=0.35,fade=out:st={dur - 0.7:.3f}:d=0.7",
         '-t', f'{dur:.3f}', *ENC, out])
    return out


def shot(i, s):
    out = f'{TMP}/s{i:02d}.mp4'
    cover = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos"
    if s[0] == 'vid':
        _, pid, ss, ln, sp = s; dur = ln / sp
        vf = (f"setpts=(PTS-STARTPTS)/{sp},fps={FPS},{cover},crop={W}:{H},"
              f"scale=w='{W}*(1+0.05*t/{dur:.3f})':h=-2:eval=frame,crop={W}:{H},{GRADE}")
        run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(ss), '-t', f'{ln:.3f}', '-i', find(pid),
             '-an', '-vf', vf, '-t', f'{dur:.3f}', *ENC, out])
    elif s[0] == 'img':
        _, pid, dur, mode = s
        if mode == 'tilt':   # fit width, move the window from bottom to top
            vf = (f"scale={W}:-2:flags=lanczos,fps={FPS},"
                  f"crop={W}:{H}:0:'(ih-{H})*(1-min(t/{dur:.3f},1))',{GRADE}")
        else:                # slow push-in
            vf = (f"{cover},crop={W}:{H},fps={FPS},"
                  f"scale=w='{W}*(1.02+0.06*t/{dur:.3f})':h=-2:eval=frame:flags=bicubic,crop={W}:{H},{GRADE}")
        run(['ffmpeg', '-loglevel', 'error', '-y', '-loop', '1', '-framerate', str(FPS), '-t', f'{dur:.3f}',
             '-i', find(pid), '-vf', vf, '-t', f'{dur:.3f}', *ENC, out])
    else:
        dur = s[1]; out = before_after(dur)
    return out, dur


def main():
    parts, t = [], 0.0
    for i, s in enumerate(SHOTS):
        p, d = shot(i, s); parts.append(p); t += d
    parts.append(end_card(END - t))
    with open(f'{TMP}/list.txt', 'w') as fh:
        fh.writelines(f"file '{p}'\n" for p in parts)
    run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{TMP}/list.txt',
         '-c', 'copy', f'{TMP}/cut.mp4'])

    inputs, chain, last = [], [], '0:v'
    for i, (txt, a, b) in enumerate(LINES):
        p = f'{TMP}/t{i}.png'; title_png(p, txt)
        inputs += ['-loop', '1', '-t', str(END), '-i', p]
        n = i + 1
        chain.append(f"[{n}]format=rgba,fade=in:st={a}:d=0.6:alpha=1,fade=out:st={b - 0.45}:d=0.45:alpha=1[t{n}]")
        chain.append(f"[{last}][t{n}]overlay=x=0:y='1330+20*max(0\\,1-(t-{a})/0.8)':enable='between(t,{a},{b})'[v{n}]")
        last = f'v{n}'
    chain.append(f"[{last}]fade=in:st=0:d=0.6,format=yuv420p[vout]")
    m = len(LINES) + 1
    chain.append(f"[{m}:a]atrim=start={MUSIC[1]}:duration={END},asetpts=PTS-STARTPTS,"
                 f"afade=in:st=0:d=0.5,afade=out:st={END - 2.5}:d=2.5,loudnorm=I=-15:TP=-1.5[aout]")
    final = os.path.join(OUT, 'danson-reel-28s-v2.mp4')
    run(['ffmpeg', '-loglevel', 'error', '-y', '-i', f'{TMP}/cut.mp4', *inputs, '-i', find(MUSIC[0]),
         '-filter_complex', ';'.join(chain), '-map', '[vout]', '-map', '[aout]', '-t', str(END),
         '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '12M', '-bufsize', '24M',
         '-pix_fmt', 'yuv420p', '-r', str(FPS), '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
         '-movflags', '+faststart', final])
    print('done:', final, f'(shots {t:.2f}s + card {END - t:.2f}s)')


if __name__ == '__main__':
    main()
