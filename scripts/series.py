"""Combine checked episodes without recompressing their video streams."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from slice import DEFAULT, OUT, FPS, RATE, inputs, target
from check_slice import check


def combine(configs):
    total = 0
    cmd = ['ffmpeg', '-v', 'error']
    filters = []
    for i, config in enumerate(configs):
        check(config)
        source = target(config)
        end = inputs(config)[-1]
        total += end
        cmd.extend(['-i', str(source)])
        # Drop encoder padding at each boundary, keeping frame-accurate sound.
        filters.append(f'[{i}:a]atrim=end_sample={end*RATE//FPS},asetpts=PTS-STARTPTS[a{i}]')
    streams = ''.join(f'[a{i}]' for i in range(len(configs)))
    filters.append(f'{streams}concat=n={len(configs)}:v=0:a=1[a]')
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        folder = Path(tmp)
        # Video-only segments prevent AAC preroll shifting the first frame.
        for i,config in enumerate(configs):
            subprocess.run(['ffmpeg','-v','error','-i',target(config),'-map','0:v:0',
                            '-c:v','copy',folder/f'{i}.mp4'],check=True)
        manifest = folder/'clips.txt'
        manifest.write_text(''.join(f"file '{i}.mp4'\nduration {inputs(c)[-1]/FPS:.9f}\n"
                                    for i,c in enumerate(configs)))
        dest = folder/'series.mp4'
        cmd.extend(['-f','concat','-safe','0','-i',str(manifest),
                    '-filter_complex',';'.join(filters),'-map',f'{len(configs)}:v:0',
                    '-map','[a]','-c:v','copy','-c:a','aac','-b:a','160k',
                    '-movflags','+faststart',str(dest)])
        subprocess.run(cmd,check=True)
        video,audio = json.loads(subprocess.check_output([
            'ffprobe','-v','error','-show_streams','-of','json',dest]))['streams']
        assert int(video['nb_frames']) == total
        for stream in (video,audio):
            assert abs(float(stream['start_time'])) < .001
            assert abs(float(stream['duration'])-total/FPS) < 1/FPS
        dest.replace(OUT/'animal-challenge.mp4')
        print('animal-challenge.mp4',total,'frames',total/FPS,'seconds')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('configs', type=Path, nargs='*',
                        default=[DEFAULT.with_name('fox.json'), DEFAULT.with_name('octopus.json'), DEFAULT])
    combine(parser.parse_args().configs)
