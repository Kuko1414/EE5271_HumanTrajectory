"""Place phone and onboard video side by side using a shared visible gesture."""
import argparse
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phone", type=Path)
    parser.add_argument("onboard", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--phone-mark", type=float, required=True)
    parser.add_argument("--onboard-mark", type=float, required=True)
    args = parser.parse_args()
    offset = args.phone_mark - args.onboard_mark
    # Both 960x1080 panels keep their original aspect ratio and share a time base.
    panel = ("setpts=PTS-STARTPTS,scale=960:1080:force_original_aspect_ratio=decrease,"
             "pad=960:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30")
    graph = f"[0:v]{panel}[wide];[1:v]{panel}[robot];[wide][robot]hstack=shortest=1[out]"
    subprocess.run(["ffmpeg", "-n", "-v", "error", "-ss", str(max(offset, 0)), "-i", str(args.phone),
                    "-ss", str(max(-offset, 0)), "-i", str(args.onboard), "-filter_complex", graph,
                    "-map", "[out]", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(args.output)], check=True)


if __name__ == "__main__":
    main()
