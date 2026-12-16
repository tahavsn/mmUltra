"""Decode the final export and compare counter transitions and audio to the timeline."""
import argparse
import array
import json
import subprocess
from PIL import Image, ImageChops, ImageStat
from slice import overlay, FPS, RATE, inputs, episodes, target, frames

def check(config):
    cfg, art, cuts, end = inputs(config)
    path = target(config)
    print(path)
    video, audio = json.loads(subprocess.check_output([
        'ffprobe','-v','error','-show_streams','-of','json',path]))['streams']
    assert (video['width'],video['height'],video['avg_frame_rate'],int(video['nb_frames'])) == (
        1080,1920,f'{FPS}/1',end)
    assert audio['codec_name']=='aac'
    cmd = ['ffmpeg','-v','error','-xerror','-i',path]
    pcm = array.array('h',subprocess.check_output(cmd+['-ar',str(RATE),'-f','s16le','-']))
    assert max(map(abs,pcm))<32767
    errors = []
    for f,*_ in cuts:
        t = f*RATE//FPS
        # The brush precedes the contact. Measure the main transient.
        onset = next(i for i in range(t-400,t+800) if abs(pcm[i])>10300)
        errors.append(abs(onset-t)/RATE)
    raw = subprocess.check_output(cmd+['-vf','crop=870:120:104:1604,scale=290:40',
                                       '-pix_fmt','gray','-f','rawvideo','-'])
    stride = 290*40
    assert len(raw)==stride*end
    # Compare opaque glyphs and outlines only. The blade travels behind the
    # counter on its way off screen and must not count as another split.
    cols = rows = 1
    for i in range(len(cuts)+1):
        if i:
            if cuts[i-1][1] == 0:
                cols += 1
            else:
                rows += 1
        layer,_ = overlay(cfg,i,cols*rows,False)
        text = layer.crop((104,1604,974,1724)).resize((290,40))
        mask = text.getchannel('A').point(lambda x: 255 if x>248 else 0)
        expected = text.convert('L')
        first = cuts[i-1][0] if i else 0
        last = cuts[i][0] if i<len(cuts) else end
        for frame in range(first,last):
            actual = Image.frombytes('L',(290,40),raw[frame*stride:(frame+1)*stride])
            diff = ImageChops.difference(actual,expected)
            assert sum(diff.histogram(mask)[90:])<18, (frame,i,cols*rows)
    print(end,'frames,',len(cuts),'counter changes, max contact offset',
          round(max(errors)*1000,2),'ms')

    # Check the title before and after the reveal, including the last frame.
    reveal = cuts[-1][0]+24
    for frame in (0,reveal-1,reveal,end-1):
        label,_ = overlay(cfg,0,1,frame>=reveal)
        region = label.crop((0,120,1080,435)).resize((360,105))
        mask = region.getchannel('A').point(lambda x: 255 if x>248 else 0)
        assert mask.getbbox(), 'Missing title'
        data = subprocess.check_output(['ffmpeg','-v','error','-ss',str(frame/FPS),
            '-i',path,'-frames:v','1','-vf','crop=1080:315:0:120:exact=1,scale=360:105',
            '-pix_fmt','gray','-f','rawvideo','-'])
        actual = Image.frombytes('L',(360,105),data)
        diff = ImageChops.difference(actual,region.convert('L'))
        assert sum(diff.histogram(mask)[90:])<24, ('title',frame)
    print('Question and answer verified at reveal frame',reveal)

    # Verify the subject itself, even when two episodes share identical timing.
    final = next(frames(cfg,art,cuts,end,[end-1]))[1]
    expected = final.crop((120,600,960,1320)).resize((84,72))
    raw = subprocess.check_output(['ffmpeg','-v','error','-ss',str((end-1)/FPS),
        '-i',path,'-frames:v','1','-vf','crop=840:720:120:600,scale=84:72',
        '-pix_fmt','rgb24','-f','rawvideo','-'])
    actual = Image.frombytes('RGB',(84,72),raw)
    error = max(ImageStat.Stat(ImageChops.difference(actual,expected)).mean)
    assert error < 8, ('Unexpected artwork',error)
    print('Final illustration verified. Maximum channel mean error',round(error,2))


if __name__ == '__main__':
    args = episodes(argparse.ArgumentParser())
    for path in args.configs:
        check(path)
