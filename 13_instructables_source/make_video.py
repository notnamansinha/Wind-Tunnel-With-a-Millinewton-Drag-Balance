"""Short demo video (1280 × 720, 30 fps) with the clips' own sound, and a laser-cutting GIF, from the team's phone clips.

Usage:  python make_video.py <folder with v1.mp4 ... v5.mp4> [--no-maker] [--silent]
  --no-maker  leave out the clip of the author and end on a name card instead (this is the version on YouTube)
  --silent    the old silent version (no sound track)
Sound: the real sound of each clip (laser, fan), levelled to the same loudness per clip and faded in and out with the
picture; the title and closing cards are silent. Portrait clips sit on a blurred copy of themselves instead of black bars.
Outputs in 12_Instructables/video/:
  demo_video_1280x720[_no_face][_sound].mp4   full quality
  demo_video_no_face_sound_upload.mp4         (--no-maker, with sound) re-encoded under 10 MB for browser upload
and source/images/gif_laser_cutting.gif
"""
import subprocess
import sys
import tempfile
from pathlib import Path

SRC = Path(sys.argv[1])
NO_MAKER = "--no-maker" in sys.argv   # leave out the clip of the author; end on a name card instead
SOUND = "--silent" not in sys.argv
HERE = Path(__file__).resolve().parent
OUTV = HERE.parent / "video"
OUTV.mkdir(exist_ok=True)
FONT = "C\\:/Windows/Fonts/arial.ttf"
FONTB = "C\\:/Windows/Fonts/arialbd.ttf"

SEGMENTS = [  # clip, start s, length s, caption
    ("v4.mp4", 0.4, 5.6, "Laser-cutting the 3 mm sheet"),
    ("v1.mp4", 1.0, 6.0, "Laser-cutting the 3 mm sheet"),
    ("v2.mp4", 0.0, 24.0, "The finished tunnel: 690 mm long, red and clear acrylic"),
    ("v3.mp4", 2.0, 26.0, "Test section, balance box and LCD"),
    ("v5.mp4", 0.0, 13.4, "Naman Kumar Sinha, ENR206, Ahmedabad University"),
]
if NO_MAKER:
    SEGMENTS = SEGMENTS[:-1]
TITLE_S, END_S = 2.5, 3.0


def run(args):
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + args, check=True)


def silence(path, dur):
    run(["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "%.3f" % dur, "-c:a", "pcm_s16le", str(path)])


with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    parts, sounds = [], []
    # title card, 2.5 s
    title = td / "p00.mp4"
    run(["-f", "lavfi", "-i", "color=c=black:s=1280x720:r=30:d=%.1f" % TITLE_S, "-vf",
         "drawtext=fontfile='%s':text='Desktop Wind Tunnel':fontcolor=white:fontsize=64:x=(w-text_w)/2:y=(h/2)-70,"
         "drawtext=fontfile='%s':text='with a millinewton drag balance':fontcolor=white:fontsize=36:x=(w-text_w)/2:y=(h/2)+10,"
         "fade=t=in:st=0:d=0.5,fade=t=out:st=2.0:d=0.5" % (FONTB, FONT), "-c:v", "libx264", "-pix_fmt", "yuv420p", str(title)])
    parts.append(title)
    silence(td / "a00.wav", TITLE_S)
    sounds.append(td / "a00.wav")
    for k, (clip, ss, dur, cap) in enumerate(SEGMENTS, 1):
        out = td / ("p%02d.mp4" % k)
        cap_esc = cap.replace(":", "\\:").replace("'", "")
        fg_bg = ("[0:v]split=2[a][b];[a]scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,boxblur=24:4,"
                 "eq=brightness=-0.12[bg];[b]scale=-2:720[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,fps=30,"
                 "drawbox=x=0:y=ih-64:w=iw:h=64:color=black@0.55:t=fill,"
                 "drawtext=fontfile='%s':text='%s':fontcolor=white:fontsize=30:x=32:y=h-47,"
                 "fade=t=in:st=0:d=0.4,fade=t=out:st=%.2f:d=0.4[v]" % (FONT, cap_esc, dur - 0.4))
        run(["-ss", str(ss), "-t", str(dur), "-i", str(SRC / clip), "-filter_complex", fg_bg, "-map", "[v]", "-an",
             "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", "-r", "30", str(out)])
        parts.append(out)
        # the clip's own sound: cut rumble below 50 Hz, level every clip to the same loudness, fade with the picture,
        # and pad/trim to exactly the picture length so sound and picture stay in step after joining
        wav = td / ("a%02d.wav" % k)
        run(["-ss", str(ss), "-t", str(dur), "-i", str(SRC / clip), "-vn", "-af",
             "highpass=f=50,loudnorm=I=-18:TP=-2:LRA=11,aresample=48000,"
             "afade=t=in:st=0:d=0.4,afade=t=out:st=%.2f:d=0.4,apad,atrim=0:%.3f" % (dur - 0.4, dur),
             "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(wav)])
        sounds.append(wav)
    if NO_MAKER:                       # closing card, 3 s
        end = td / "p99.mp4"
        run(["-f", "lavfi", "-i", "color=c=black:s=1280x720:r=30:d=%.1f" % END_S, "-vf",
             "drawtext=fontfile='%s':text='Desktop Wind Tunnel':fontcolor=white:fontsize=52:x=(w-text_w)/2:y=(h/2)-60,"
             "drawtext=fontfile='%s':text='Naman Kumar Sinha  |  ENR206, Ahmedabad University':fontcolor=white:fontsize=30:x=(w-text_w)/2:y=(h/2)+12,"
             "fade=t=in:st=0:d=0.5,fade=t=out:st=2.5:d=0.5" % (FONTB, FONT), "-c:v", "libx264", "-pix_fmt", "yuv420p", str(end)])
        parts.append(end)
        silence(td / "a99.wav", END_S)
        sounds.append(td / "a99.wav")
    lst = td / "list.txt"
    lst.write_text("".join("file '%s'\n" % p.as_posix() for p in parts), encoding="utf-8")
    picture = td / "picture.mp4"
    run(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(picture)])
    final = OUTV / ("demo_video_1280x720%s%s.mp4" % ("_no_face" if NO_MAKER else "", "_sound" if SOUND else ""))
    if SOUND:
        alst = td / "alist.txt"
        alst.write_text("".join("file '%s'\n" % p.as_posix() for p in sounds), encoding="utf-8")
        sound = td / "sound.wav"
        run(["-f", "concat", "-safe", "0", "-i", str(alst), "-c", "copy", str(sound)])
        run(["-i", str(picture), "-i", str(sound), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
             "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(final)])
    else:
        run(["-i", str(picture), "-c", "copy", "-movflags", "+faststart", str(final)])
    print(final, round(final.stat().st_size / 1e6, 1), "MB")

    if NO_MAKER and SOUND:             # smaller copy for uploading through a browser tool with a 10 MB limit
        up = OUTV / "demo_video_no_face_sound_upload.mp4"
        log = str(td / "x264pass")
        common = ["-i", str(final), "-c:v", "libx264", "-preset", "slow", "-b:v", "880k", "-pix_fmt", "yuv420p",
                  "-passlogfile", log]
        run(common + ["-pass", "1", "-an", "-f", "mp4", "NUL"])
        run(common + ["-pass", "2", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(up)])
        print(up, round(up.stat().st_size / 1e6, 1), "MB")

# GIF of the laser at work (Instructables shows animated GIFs inline)
gif = HERE / "images" / "gif_laser_cutting.gif"
run(["-ss", "1.0", "-t", "3.2", "-i", str(SRC / "v4.mp4"), "-filter_complex",
     "fps=12,crop=iw:iw*1.15:0:(ih-iw*1.15)/2,scale=420:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
     str(gif)])
print(gif, round(gif.stat().st_size / 1e6, 2), "MB")
