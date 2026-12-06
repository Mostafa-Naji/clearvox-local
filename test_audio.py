import subprocess
import tempfile
import unittest
from pathlib import Path

from audio import PRESETS, enhance, probe_media


def video_hash(path):
    return subprocess.check_output(['ffmpeg','-v','error','-i',str(path),
                                    '-map','0:v:0','-c','copy','-f','hash','-'])


class AudioTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'fixture.mp4'
        subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','testsrc2=size=160x120',
                        '-f','lavfi','-i','sine=frequency=440:sample_rate=48000',
                        '-t','1.2','-c:v','libx264','-c:a','aac',str(self.path)],check=True)

    def test_copy_video(self):
        out = enhance(self.path,'auto','video')
        self.assertEqual(video_hash(out), video_hash(self.path))
        self.assertEqual(probe_media(out)['audio_codec'],'aac')

    def test_presets(self):
        for preset in PRESETS:
            with self.subTest(preset=preset):
                out = enhance(self.path,preset,'audio')
                self.assertGreater(out.stat().st_size,1000)
                out.unlink()

    def test_invalid_options(self):
        with self.assertRaises(ValueError):
            enhance(self.path,'unknown','audio')

    def test_missing_audio(self):
        silent = self.path.parent / 'silent.mp4'
        subprocess.run(['ffmpeg','-v','error','-i',str(self.path),'-an','-c:v','copy',str(silent)],check=True)
        with self.assertRaisesRegex(ValueError,'audio stream'):
            enhance(silent,'voice','video')
