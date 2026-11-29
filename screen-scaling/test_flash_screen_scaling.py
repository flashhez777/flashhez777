import unittest
import flash_screen_scaling as s
class TestScalingMath(unittest.TestCase):
 def test_aspect_uniform(self):
  x,y=s.factors("aspect",(1280,1024),(1920,1080)); self.assertAlmostEqual(x,y); self.assertAlmostEqual(x,1.0546875)
 def test_stretched(self):
  x,y=s.factors("stretched",(1280,1024),(1920,1080)); self.assertAlmostEqual(x,1.5); self.assertAlmostEqual(y,1.0546875)
 def test_none(self): self.assertEqual(s.factors("none",(640,480),(1920,1080)),(1.0,1.0))
 def test_gpu_rejected(self):
  with self.assertRaises(RuntimeError): s.factors("gpu",(640,480),(1920,1080))
if __name__=="__main__": unittest.main()
