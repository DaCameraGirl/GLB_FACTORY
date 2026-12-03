"""Assemble horizontal (1920x1080) and vertical (1080x1920) RepoRoulette Studio showcase previews from the 5 transitions."""
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[2]
TRANS_DIR = ROOT / 'public' / 'creatures' / 'mantis_shrimp' / 'transitions'

CLIPS = [
    ('01_camera_punch.mp4', '01 // CAMERA PUNCH'),
    ('02_side_punch.mp4', '02 // SIDE PUNCH'),
    ('03_double_punch.mp4', '03 // DOUBLE PUNCH'),
    ('04_bubble_entrance.mp4', '04 // BUBBLE ENTRANCE'),
    ('05_logo_reveal.mp4', '05 // LOGO REVEAL'),
]


def setup_vse_scene(width, height, out_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.fps = 24
    scene.sequence_editor_create()
    scene.render.image_settings.media_type = 'VIDEO'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.ffmpeg.format = 'MPEG4'
    scene.render.ffmpeg.codec = 'H264'
    scene.render.ffmpeg.constant_rate_factor = 'HIGH'
    scene.render.ffmpeg.audio_codec = 'AAC'
    scene.render.ffmpeg.audio_bitrate = 192
    scene.render.filepath = str(out_path)
    return scene


def add_title_text(seq, name, text, start, end, channel, loc_y, size, color=(0.95, 0.98, 1.0, 1.0)):
    st = seq.strips.new_effect(name=name, type='TEXT', channel=channel, frame_start=start, length=max(1, end - start))
    st.text = text
    st.font_size = size
    st.color = color
    st.location = (0.5, loc_y)
    st.alignment_x = 'CENTER'
    st.anchor_x = 'CENTER'
    st.anchor_y = 'CENTER'
    st.use_shadow = True
    return st


def build_horizontal():
    out = TRANS_DIR / 'showcase_horizontal_1920x1080.mp4'
    scene = setup_vse_scene(1920, 1080, out)
    seq = scene.sequence_editor

    # Dark underwater backdrop
    bg = seq.strips.new_effect(name='BG', type='COLOR', channel=1, frame_start=1, length=500)
    bg.color = (0.015, 0.055, 0.095)

    # Opening card (40 frames)
    add_title_text(seq, 'Intro_Main', 'REPOROULETTE STUDIO', 1, 40, 3, 0.54, 74, (0.98, 0.80, 0.28, 1.0))
    add_title_text(seq, 'Intro_Sub', 'PEACOCK MANTIS SHRIMP MASCOT & TRANSITIONS', 1, 40, 4, 0.43, 34, (0.28, 0.94, 0.84, 1.0))

    cursor = 41
    for fname, label in CLIPS:
        fpath = TRANS_DIR / fname
        mov = seq.strips.new_movie(name=fname, filepath=str(fpath), channel=2, frame_start=cursor)
        dur = int(mov.frame_final_duration)
        snd = seq.strips.new_sound(name=f'{fname}_snd', filepath=str(fpath), channel=5, frame_start=cursor)
        add_title_text(seq, f'{fname}_lbl', label, cursor, cursor + dur, 4, 0.08, 30, (0.85, 0.97, 1.0, 0.92))
        cursor += dur

    bg.frame_final_end = cursor - 1
    scene.frame_start = 1
    scene.frame_end = cursor - 1
    bpy.ops.render.render(animation=True)
    print('RENDERED', out)


def build_vertical():
    out = TRANS_DIR / 'showcase_vertical_1080x1920.mp4'
    scene = setup_vse_scene(1080, 1920, out)
    seq = scene.sequence_editor

    bg = seq.strips.new_effect(name='BG', type='COLOR', channel=1, frame_start=1, length=500)
    bg.color = (0.012, 0.048, 0.088)

    # Persistent top & bottom branding for 9:16 vertical showcase
    add_title_text(seq, 'Top_Brand', 'REPOROULETTE STUDIO', 1, 500, 6, 0.84, 54, (0.98, 0.80, 0.28, 1.0))
    add_title_text(seq, 'Top_Sub', 'MANTIS SHRIMP SIGNATURE TRANSITIONS', 1, 500, 7, 0.79, 26, (0.28, 0.94, 0.84, 1.0))

    # Opening card (36 frames)
    add_title_text(seq, 'V_Intro', 'CAVITATION SERIES', 1, 36, 4, 0.50, 56, (0.92, 0.98, 1.0, 1.0))

    cursor = 37
    for fname, label in CLIPS:
        fpath = TRANS_DIR / fname
        mov = seq.strips.new_movie(name=fname, filepath=str(fpath), channel=2, frame_start=cursor)
        # Scale 1920x1080 to fit nicely in 1080x1920 (width=1080 -> 0.5625 scale, or 0.72 with slight crop for punchy vertical)
        mov.transform.scale_x = 0.68
        mov.transform.scale_y = 0.68
        dur = int(mov.frame_final_duration)
        seq.strips.new_sound(name=f'{fname}_snd', filepath=str(fpath), channel=5, frame_start=cursor)
        add_title_text(seq, f'{fname}_lbl', label, cursor, cursor + dur, 4, 0.22, 34, (0.92, 0.98, 1.0, 0.95))
        cursor += dur

    bg.frame_final_end = cursor - 1
    for s in seq.strips_all:
        if s.name in {'Top_Brand', 'Top_Sub'}:
            s.frame_final_end = cursor - 1
    scene.frame_start = 1
    scene.frame_end = cursor - 1
    bpy.ops.render.render(animation=True)
    print('RENDERED', out)


if __name__ == '__main__':
    build_horizontal()
    build_vertical()
