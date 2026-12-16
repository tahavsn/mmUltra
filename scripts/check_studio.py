"""Offline smoke checks using temporary Studio state and the installed renderers."""
import base64
import io
import tempfile
import uuid
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import engine


def check(key, options, preview=True, card=False, image=None):
    folder=engine.WORK/uuid.uuid4().hex
    folder.mkdir(parents=True)
    engine.render(dict(key=key,options=options,preview=preview,card=card,lang='en',image=image),folder,lambda stage: None)
    if preview:
        assert (folder/'preview.jpg').stat().st_size>10000
        with Image.open(folder/'preview.jpg') as im:
            im.verify()
    return folder


def test():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        with patch.multiple(engine,WORK=root/'jobs',PROFILE=root/'mine.json'):
            p=engine.profile()
            p['handle']='@example'
            engine.write(engine.PROFILE,engine.validate_profile(p))
            assert engine.profile()['handle']=='@example'
            try:
                engine.validate_profile(dict(p,seconds=-1))
            except ValueError:
                pass
            else:
                raise AssertionError('Accepted a negative duration')
            buf=io.BytesIO()
            Image.new('RGB',(180,300),'gold').save(buf,'JPEG')
            check('slice',dict(engine.DEFAULTS['slice'],answer='GOLD!'),
                  image=base64.b64encode(buf.getvalue()).decode())
            for key in ('arena','orbit'):
                check(key,engine.DEFAULTS[key])
        with patch.multiple(engine,WORK=root/'jobs',PROFILE=root/'mine.json',RENDERS=root/'renders'):
            engine.RENDERS.mkdir()
            # Make a small local example to exercise the cached-video path and the card.
            video=engine.RENDERS/'slice-hd.mp4'
            engine.subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=360x640:r=30',
                '-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t','1','-c:v','libx264','-c:a','aac',video],
                check=True)
            plain=check('slice',engine.DEFAULTS['slice'],False)
            assert (plain/'slice-en.mp4').read_bytes()==video.read_bytes()
            check('slice',engine.DEFAULTS['slice'],False,True)
            entries=engine.exports()
            assert len(entries)==2 and abs(entries[0]['seconds']-1-p['seconds'])<.05
            assert engine.source('train',dict(lang='de',mode='explainer'))=='train-jump-explainer-de'
    print('Studio profile, image upload, previews, export history and closing card passed.')


if __name__=='__main__':
    test()
