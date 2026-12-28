# -*- coding: utf-8 -*-
"""make_edit.py — builds 05_edit/edit.blend (Blender VSE master: 3 image-sequence strips + original audio + H.264/AAC output).

Run: blender-launcher.exe --background --factory-startup --python 05_edit/make_edit.py
"""
import bpy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EDIT_BLEND = os.path.join(HERE, "edit.blend")

SHOTS = [
    ("S01_Opening", "shot_01", 1, 120, 1),
    ("S02_Extraction", "shot_02", 121, 288, 2),
    ("S03_Afterglow_EndCard", "shot_03", 289, 432, 3),
]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = "EDIT_Mornroast_18s"
    sc.render.fps = 24
    sc.render.fps_base = 1.0
    sc.frame_start = 1
    sc.frame_end = 432
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.resolution_percentage = 100
    sc.render.use_sequencer = True
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    sc.display_settings.display_device = "sRGB"
    sc.sequencer_colorspace_settings.name = "sRGB"

    # save first so '//' relative paths resolve against 05_edit/edit.blend
    bpy.ops.wm.save_as_mainfile(filepath=EDIT_BLEND)
    bpy.context.preferences.filepaths.use_relative_paths = True

    sc.sequence_editor_create()
    se = sc.sequence_editor
    strips = se.strips

    for name, folder, f0, f1, ch in SHOTS:
        rel_first = f"//../04_render/{folder}/frame_{f0:04d}.png"
        st = strips.new_image(name, rel_first, ch, f0)
        st.colorspace_settings.name = "sRGB"
        for f in range(f0 + 1, f1 + 1):
            st.elements.append(f"frame_{f:04d}.png")
        st.frame_final_start = f0
        st.frame_final_end = f1 + 1
        st.blend_type = "REPLACE"
        print("strip", name, "elements", len(st.elements), "range", st.frame_final_start, st.frame_final_end)

    snd = strips.new_sound("AUDIO_Original_48k_Stereo", "//../06_audio/mornroast_coffee_ad_audio.wav", 4, 1)
    snd.volume = 1.0
    snd.frame_final_start = 1
    snd.frame_final_end = 433

    # output: H.264 / yuv420p / 24 fps / AAC 320k via Blender FFmpeg
    ff = sc.render.ffmpeg
    sc.render.image_settings.media_type = "VIDEO"
    sc.render.image_settings.file_format = "FFMPEG"
    ff.format = "MPEG4"
    ff.codec = "H264"
    ff.constant_rate_factor = "HIGH"
    ff.ffmpeg_preset = "GOOD"
    ff.gopsize = 12
    ff.audio_codec = "AAC"
    ff.audio_bitrate = 320
    ff.audio_mixrate = 48000
    ff.audio_channels = "STEREO"
    sc.render.filepath = "//../07_output/coffee_ad_1080p24.mp4"
    sc.render.use_file_extension = True

    bpy.ops.wm.save_mainfile()
    print("SAVED", EDIT_BLEND)


if __name__ == "__main__":
    main()