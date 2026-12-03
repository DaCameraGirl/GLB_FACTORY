"""Build contact sheet, verify alpha compositing over light/dark footage, and assemble review package."""
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SHRIMP_DIR = ROOT / 'public' / 'creatures' / 'mantis_shrimp'
TRANS_DIR = SHRIMP_DIR / 'transitions'
FRAMES_DIR = TRANS_DIR / '_frames' / 'v2_clear_rainbow'
REVIEW_DIR = SHRIMP_DIR / 'review'
REVIEW_DIR.mkdir(parents=True, exist_ok=True)

SPECS = [
    ('01_camera_punch', '01 Camera Punch', [14, 32, 46]),
    ('02_side_punch', '02 Side Punch', [18, 32, 46]),
    ('03_double_punch', '03 Double Punch', [26, 44, 58]),
    ('04_bubble_entrance', '04 Bubble Entrance', [20, 44, 68]),
    ('05_logo_reveal', '05 Logo Reveal', [22, 29, 54]),
]


def composite_over(rgba_img, bg_rgb):
    arr = np.asarray(rgba_img, dtype=np.float32) / 255.0
    rgb = arr[..., :3]
    a = arr[..., 3:4]
    bg = np.array(bg_rgb, dtype=np.float32).reshape(1, 1, 3) / 255.0
    out = rgb * a + bg * (1.0 - a)
    return Image.fromarray(np.uint8(np.clip(out * 255.0, 0, 255)), 'RGB')


def build_contact_sheet():
    tw, th = 480, 270
    pad = 16
    label_h = 34
    cols = 3
    rows = len(SPECS)
    W = pad + cols * (tw + pad)
    H = pad + rows * (th + label_h + pad)
    sheet = Image.new('RGB', (W, H), (10, 24, 34))
    draw = ImageDraw.Draw(sheet)

    for r, (stem, title, frames) in enumerate(SPECS):
        y0 = pad + r * (th + label_h + pad)
        draw.text((pad, y0 + 6), f'{title}  (frames {frames[0]}, {frames[1]}, {frames[2]})', fill=(120, 235, 220))
        for c, f in enumerate(frames):
            fp = FRAMES_DIR / stem / f'f_{f:04d}.png'
            im = Image.open(fp).convert('RGBA').resize((tw, th), Image.Resampling.LANCZOS)
            comp = composite_over(im, (14, 52, 78))
            x0 = pad + c * (tw + pad)
            sheet.paste(comp, (x0, y0 + label_h))

    out = REVIEW_DIR / 'contact_sheet.png'
    sheet.save(out)
    print('SAVED', out)


def verify_alpha_compositing():
    """Verify alpha channel integrity and render side-by-side light vs dark compositing proof."""
    tw, th = 480, 270
    pad = 16
    label_h = 30
    W = pad + 2 * (tw + pad)
    H = pad + len(SPECS) * (th + label_h + pad)
    board = Image.new('RGB', (W, H), (22, 28, 34))
    draw = ImageDraw.Draw(board)

    for r, (stem, title, frames) in enumerate(SPECS):
        hero_f = frames[1]
        fp = FRAMES_DIR / stem / f'f_{hero_f:04d}.png'
        im = Image.open(fp).convert('RGBA')
        alpha = np.asarray(im)[..., 3]
        assert alpha.min() == 0, (stem, 'no transparent background pixels', alpha.min())
        assert alpha.max() >= 220, (stem, 'no solid foreground pixels', alpha.max())

        thumb = im.resize((tw, th), Image.Resampling.LANCZOS)
        comp_light = composite_over(thumb, (235, 244, 248))
        comp_dark = composite_over(thumb, (10, 20, 32))

        y0 = pad + r * (th + label_h + pad)
        draw.text((pad, y0 + 6), f'{title} — Alpha Verified (Light vs Dark)', fill=(245, 210, 100))
        board.paste(comp_light, (pad, y0 + label_h))
        board.paste(comp_dark, (pad + tw + pad, y0 + label_h))

    out = REVIEW_DIR / 'alpha_composite_verify.png'
    board.save(out)
    print('SAVED', out)


def assemble_review_folder():
    files_to_copy = [
        SHRIMP_DIR / 'mantis_shrimp_animated.glb',
        SHRIMP_DIR / 'mantis_shrimp_render.png',
        TRANS_DIR / 'showcase_horizontal_1920x1080.mp4',
        TRANS_DIR / 'showcase_vertical_1080x1920.mp4',
    ]
    for stem, _, _ in SPECS:
        files_to_copy.append(TRANS_DIR / f'{stem}.mp4')
        files_to_copy.append(TRANS_DIR / f'{stem}_alpha.webm')

    for src in files_to_copy:
        assert src.exists(), f'Missing deliverable: {src}'
        dst = REVIEW_DIR / src.name
        shutil.copy2(src, dst)
        print('COPIED', dst)


if __name__ == '__main__':
    build_contact_sheet()
    verify_alpha_compositing()
    assemble_review_folder()
