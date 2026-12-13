#!/usr/bin/env python3
"""Danson: 28 s cinematic reel (9:16) built from on-site footage.

Usage: python3 ad/reel/build.py <folder with source clips>
Output: ad/out/danson-reel-28s.mp4
Edit SHOTS / LINES / END below to change the cut or the copy.
"""
import glob, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC = sys.argv[1] if len(sys.argv) > 1 else '.'
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, '..', 'fonts')
OUT = os.path.join(HERE, '..', 'out')
TMP = os.path.join(OUT, 'reel_tmp')
os.makedirs(TMP, exist_ok=True)
W, H, FPS = 1080, 1920, 30

NAVY = (17, 22, 31)        # end-card background, from the existing danson. reels
TEAL = (22, 160, 170)      # CTA button
CREAM = (245, 242, 236)

# (file id prefix, source start s, source length s, speed). 120 fps clips get real slow motion.
SHOTS = [
    ('a08d38ab', 0.00, 0.75, 0.25),   # Salamander label, macro
    ('cbc5028b', 15.5, 1.00, 0.40),   # frames on pallets
    ('fec8628d', 3.00, 1.75, 0.70),   # delivery, forklift
    ('3ba5e51f', 0.30, 1.00, 1 / 3),  # installer with level
    ('d8165c64', 1.60, 1.50, 0.50),   # sealing
    ('fba69f2c', 2.80, 1.20, 0.40),   # team places a large window
    ('7a1238a3', 16.8, 2.00, 0.60),   # finished interior, light
    ('9bdc2373', 4.00, 3.00, 1.00),   # facade
]
MUSIC = ('d9c7858f', 0.0)            # "Niet zonder hoop", from 0 s
END = 28.0

# (text, start, end) on the timeline
LINES = [
    ('Het begint met precisie.', 0.8, 2.8),
    ('Vandaag geleverd.', 5.6, 7.9),
    ('Vakkundig geplaatst.', 11.2, 13.9),
    ('Meer licht. Meer rust.', 17.2, 19.9),
    ('Van opmeting tot plaatsing.', 20.6, 23.0),
]

GRADE = ("eq=contrast=1.10:saturation=0.80:brightness=-0.035:gamma=0.97,"
         "colorbalance=rs=-0.04:gs=-0.01:bs=0.05:rh=0.04:bh=-0.03,"
         "vignette=angle=PI/4.2,noise=alls=4:allf=t")


def run(cmd):
    subprocess.run(cmd, check=True)


def font(w, size):
    return ImageFont.truetype(os.path.join(FONTS, f'inter{w}.ttf'), size)


def text_png(path, txt, size=66, weight=600):
    img = Image.new('RGBA', (W, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(weight, size)
    tw = d.textlength(txt, font=f)
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text(((W - tw) / 2, 70), txt, font=f, fill=(0, 0, 0, 170))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(14)))
    ImageDraw.Draw(img).text(((W - tw) / 2, 70), txt, font=f, fill=(250, 250, 250, 255))
    img.save(path)


def end_layers():
    """Three transparent layers so they can fade in one after another."""
    def centered(d, y, txt, f, fill):
        d.text(((W - d.textlength(txt, font=f)) / 2, y), txt, font=f, fill=fill)

    logo = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(logo)
    centered(d, 700, 'danson.', font(700, 170), CREAM)
    centered(d, 920, 'RAMEN & DEUREN', font(600, 38), (160, 168, 180))
    logo.save(f'{TMP}/end1.png')

    cta = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cta)
    f = font(600, 40); label = 'Plan uw gratis opmeting'
    bw = d.textlength(label, font=f) + 110
    d.rounded_rectangle(((W - bw) / 2, 1150, (W + bw) / 2, 1260), radius=55, fill=TEAL)
    centered(d, 1182, label, f, (255, 255, 255))
    cta.save(f'{TMP}/end2.png')

    url = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(url)
    centered(d, 1660, 'danson.be', font(300, 44), (200, 205, 212))
    url.save(f'{TMP}/end3.png')


def find(prefix):
    m = glob.glob(os.path.join(SRC, prefix + '*'))
    if not m:
        sys.exit(f'clip not found: {prefix}*')
    return m[0]


def main():
    # 1. every shot: trim, retime, cover 9:16, slow push-in, grade
    parts, t = [], 0.0
    for i, (pid, ss, ln, sp) in enumerate(SHOTS):
        dur = ln / sp
        out = f'{TMP}/s{i}.mp4'
        push = 0.045 + 0.02 * (i % 2)
        vf = (f"setpts=(PTS-STARTPTS)/{sp},fps={FPS},"
              f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},"
              f"scale=w='{W}*(1+{push}*t/{dur:.3f})':h=-2:eval=frame:flags=bicubic,crop={W}:{H},"
              f"{GRADE},format=yuv420p")
        if i == len(SHOTS) - 1:  # dip to black before the end card
            vf += f",fade=out:st={dur - 0.4:.3f}:d=0.4"
        run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(ss), '-t', f'{ln:.3f}', '-i', find(pid),
             '-an', '-vf', vf, '-t', f'{dur:.3f}', '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', out])
        parts.append(out); t += dur

    # 2. end card fills the rest
    card = END - t
    end_layers()
    out = f'{TMP}/end.mp4'
    run(['ffmpeg', '-loglevel', 'error', '-y',
         '-f', 'lavfi', '-i', f'color=c=0x{NAVY[0]:02x}{NAVY[1]:02x}{NAVY[2]:02x}:s={W}x{H}:r={FPS}:d={card:.3f}',
         '-loop', '1', '-i', f'{TMP}/end1.png', '-loop', '1', '-i', f'{TMP}/end2.png', '-loop', '1', '-i', f'{TMP}/end3.png',
         '-filter_complex',
         "[1]format=rgba,fade=in:st=0.5:d=0.9:alpha=1[a];[2]format=rgba,fade=in:st=1.4:d=0.7:alpha=1[b];"
         "[3]format=rgba,fade=in:st=1.9:d=0.7:alpha=1[c];"
         "[0][a]overlay=shortest=1[x];[x][b]overlay=shortest=1[y];[y][c]overlay=shortest=1,"
         f"noise=alls=3:allf=t,fade=in:st=0:d=0.4,fade=out:st={card - 0.6:.3f}:d=0.6,format=yuv420p",
         '-t', f'{card:.3f}', '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', out])
    parts.append(out)

    with open(f'{TMP}/list.txt', 'w') as fh:
        fh.writelines(f"file '{p}'\n" for p in parts)
    run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{TMP}/list.txt', '-c', 'copy', f'{TMP}/cut.mp4'])

    # 3. titles, fades from/to black, music
    inputs, chain, last = [], [], '0:v'
    for i, (txt, a, b) in enumerate(LINES):
        p = f'{TMP}/t{i}.png'; text_png(p, txt)
        inputs += ['-loop', '1', '-t', str(END), '-i', p]
        n = i + 1
        chain.append(f"[{n}]format=rgba,fade=in:st={a}:d=0.7:alpha=1,fade=out:st={b - 0.5}:d=0.5:alpha=1[t{n}]")
        y = f"1380+22*max(0\\,1-(t-{a})/0.9)"
        chain.append(f"[{last}][t{n}]overlay=x=0:y='{y}':enable='between(t,{a},{b})'[v{n}]")
        last = f'v{n}'
    shots_end = t
    chain.append(f"[{last}]fade=in:st=0:d=0.7,format=yuv420p[vout]")
    m = len(LINES) + 1
    chain.append(f"[{m}:a]atrim=start={MUSIC[1]}:duration={END},asetpts=PTS-STARTPTS,"
                 f"afade=in:st=0:d=0.5,afade=out:st={END - 2.5}:d=2.5,loudnorm=I=-15:TP=-1.5[aout]")
    final = os.path.join(OUT, 'danson-reel-28s.mp4')
    run(['ffmpeg', '-loglevel', 'error', '-y', '-i', f'{TMP}/cut.mp4', *inputs, '-i', find(MUSIC[0]),
         '-filter_complex', ';'.join(chain), '-map', '[vout]', '-map', '[aout]', '-t', str(END),
         '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '12M', '-bufsize', '24M',
         '-pix_fmt', 'yuv420p', '-r', str(FPS), '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
         '-movflags', '+faststart', final])
    print('done:', final, f'(shots {shots_end:.2f}s + card {card:.2f}s)')


if __name__ == '__main__':
    main()
