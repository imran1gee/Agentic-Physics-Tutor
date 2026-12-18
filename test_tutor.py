import math
import unittest
from tutor_physics import Launch, call_tool
from tutor_agent import QUESTIONS, grade, next_question, scripted_reply

class PhysicsTests(unittest.TestCase):
    def test_default(self):
        s=Launch()
        self.assertAlmostEqual(s.duration,2*s.vy/s.gravity)
        self.assertAlmostEqual(s.summary()["range_m"],400*math.sin(math.pi/3)/9.81)
        self.assertTrue(s.verify()["ok"])
    def test_mass_invariance(self):
        a,b=Launch(mass=1),Launch(mass=3)
        self.assertEqual(a.summary()["range_m"],b.summary()["range_m"])
        self.assertEqual(b.forces()["force_y_N"],3*a.forces()["force_y_N"])
    def test_ground_and_apex(self):
        for s in [Launch(height=5),Launch(angle=90),Launch(angle=0),Launch(speed=0),Launch(gravity=1.62),Launch(height=12,speed=0)]:
            self.assertTrue(s.verify()["ok"])
            self.assertAlmostEqual(s.state(s.duration)["y_m"],0)
            self.assertAlmostEqual(s.state(s.vy/s.gravity)["vy_m_s"],0)
    def test_invalid(self):
        with self.assertRaises(ValueError): Launch(mass=0)
        self.assertIn("error",call_tool(Launch(),"state_at_time",{"time_s":999}))
        self.assertIn("error",call_tool(Launch(),"eval",{"expression":"bad"}))
    def test_tutor(self):
        s=Launch()
        q=next_question({})
        self.assertFalse(grade(s,q,1)["correct"])
        self.assertEqual(next_question({q["id"]:False})["id"],q["id"])
        self.assertTrue(grade(s,q,0)["correct"])
        self.assertNotEqual(next_question({q["id"]:True})["id"],q["id"])
        self.assertIsNone(next_question({q["id"]:True for q in QUESTIONS}))
        answer,trace=scripted_reply(s,"What is the acceleration?",0)
        self.assertIn("9.81",answer)
        self.assertEqual(trace[-1]["tool"],"verify_physics")
        self.assertTrue(trace[-1]["result"]["ok"])
    def test_every_scenario(self):
        for speed in [0,5,20,50]:
            for angle in [0,30,45,90]:
                for height in [0,5,30]:
                    for gravity in [1.62,3.71,9.81]:
                        self.assertTrue(Launch(speed,angle,height,1,gravity).verify()["ok"])
if __name__=="__main__": unittest.main()
