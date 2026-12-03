import unittest,random
from light_tracking import track_frames,layer_keys
class TrackingTests(unittest.TestCase):
    def test_motion_and_keyframes(self):
        rng=random.Random(7);w,h=160,90;rw,rh=24,20
        obj=bytes(rng.randrange(20,230) for _ in range(rw*rh))
        frames=[]
        for x,y in [(20,20),(24,22),(28,24),(32,26)]:
            frame=bytearray([20]*(w*h))
            for r in range(rh):frame[(y+r)*w+x:(y+r)*w+x+rw]=obj[r*rw:(r+1)*rw]
            frames.append(bytes(frame))
        rows=track_frames(frames,w,h,(20,20,rw,rh))
        self.assertAlmostEqual(rows[-1]['x'],32/w,places=4)
        keys=layer_keys([{'time':i/4,**r} for i,r in enumerate(rows)],1)
        self.assertEqual(len(keys),8);self.assertEqual(keys[-2]['value'],32/w)
    def test_flat_region_rejected(self):
        with self.assertRaises(ValueError):track_frames([bytes([10]*14400)],160,90,(20,20,24,20))
