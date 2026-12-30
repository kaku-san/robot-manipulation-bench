"""Cup grasp depth and observational recording for Phase 10."""
from pathlib import Path
import hashlib, subprocess, tempfile
import numpy as np
from nine import run

original_band = run.Guard.band

def rim_band(self):
    reference = original_band(self)
    # Use only the geometry estimated by the policy, in millimetres.
    if self.h <= 110:
        return max(reference, self.h - 23.)
    return reference


def record(i, arm, directory, stem, adaptive=True):
    frames = []
    original_rgbd, original_spawn = run.rgbd, run.spawn
    def capture(env):
        rgb, depth = original_rgbd(env)
        frames.append(np.ascontiguousarray(rgb, dtype=np.uint8).copy())
        return rgb, depth
    def spawn(j):
        env = original_spawn(j)
        close = env.close
        def finish():
            try:
                capture(env)
            finally:
                close()
        env.close = finish
        return env
    run.rgbd, run.spawn = capture, spawn
    run.Guard.band = rim_band if adaptive else original_band
    try:
        result = run.trial(i, arm)
    finally:
        run.rgbd, run.spawn = original_rgbd, original_spawn
        run.Guard.band = original_band
    assert len(frames) == (result['steps']+1)//2+1
    height,width,channels = frames[0].shape
    assert channels == 3 and frames[0].std() > 5
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder)/'clip.mp4'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgb24',
                        '-s',f'{width}x{height}','-framerate','10','-i','pipe:0','-an',
                        '-c:v','libx264','-preset','veryfast','-crf','20','-threads','1',
                        '-pix_fmt','yuv420p','-movflags','+faststart',str(out)],
                        input=np.stack(frames).tobytes(),check=True)
        b = out.read_bytes()
    (directory/(stem+'.mp4')).write_bytes(b)
    result.update(video=stem+'.mp4', frames=len(frames), video_sha256=hashlib.sha256(b).hexdigest())
    return result
