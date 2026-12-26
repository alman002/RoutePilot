import json, unittest, threading
from urllib import request, error
from http.server import HTTPServer
import numpy as np
from gymnasium.utils.env_checker import check_env
from routepilot.env import floor, Layout, Warehouse
from routepilot.learning import train, rollout
from routepilot.server import Handler


class Dynamics(unittest.TestCase):
    def test_seeds(self):
        self.assertEqual(floor(11),floor(11)); self.assertNotEqual(floor(11),floor(23))
    def test_env_contract(self):
        check_env(Warehouse(floor()), skip_render_check=True)
    def test_collision_boundary(self):
        env=Warehouse(floor()); s,_=env.reset(); n,r,e,t,i=env.step(3)
        self.assertEqual((n,r,e,t,i["event"]),(s,-2,False,False,"collision"))
    def test_collision_shelf(self):
        env=Warehouse(floor()); env.reset(); env.pos=(3,1)
        n,r,_,_,info=env.step(1); self.assertEqual((env.pos,r,info["event"]),((3,1),-2,"collision"))
    def test_unreachable(self):
        rows=list(floor().rows); rows[6]="..#D#....."; rows[5]=rows[5][:3]+"#"+rows[5][4:]
        with self.assertRaisesRegex(ValueError,"Unreachable"): Layout(tuple(rows))
    def test_invalid_layout(self):
        with self.assertRaises(ValueError): Layout(("...",))
        with self.assertRaises(ValueError): Layout(tuple(x.replace("P","D") for x in floor().rows))
    def test_episode_limit(self):
        env=Warehouse(floor(),limit=1);env.reset();_,_,end,tr,_=env.step(3)
        self.assertTrue(tr);self.assertFalse(end)
        with self.assertRaises(RuntimeError):env.step(3)
    def test_delivery_and_phase(self):
        l=floor();env=Warehouse(l,limit=len(l.reference()));env.reset()
        before=env.state; events=[]
        for a in l.reference():
            s,r,end,tr,info=env.step(a);events.append(info["event"])
            if info["event"]=="pickup": self.assertGreaterEqual(s,70)
        self.assertEqual(events.count("pickup"),1); self.assertEqual(events[-1],"deliver")
        self.assertTrue(end);self.assertFalse(tr);self.assertEqual(r,25);self.assertLess(before,70)
    def test_empty_cart_dock(self):
        e=Warehouse(floor());e.reset();e.pos=(6,4);_,r,end,_,_=e.step(3)
        self.assertFalse(end);self.assertEqual(r,-1)

class Learning(unittest.TestCase):
    def test_deterministic(self):
        a,h=train(floor(),3,50);b,k=train(floor(),3,50)
        np.testing.assert_array_equal(a,b);self.assertEqual(h,k)
    def test_replay(self):
        l=floor();q,_=train(l);r=rollout(l,"q",q)
        self.assertTrue(r["success"]);self.assertEqual(r["steps"],len(l.reference()));self.assertEqual(r["excessSteps"],0)
        self.assertEqual(len(r["frames"]),r["steps"]+1)
        self.assertEqual(r,rollout(l,"q",q,999))
    def test_random_denominator(self):
        r=rollout(floor(),"random",seed=103)
        self.assertFalse(r["success"]);self.assertIsNone(r["excessSteps"])
    def test_bfs_lower_bound(self):
        for seed in range(12):
            l=floor(seed);r=rollout(l,"bfs")
            self.assertTrue(r["success"]);self.assertEqual(0,r["excessSteps"])
            self.assertEqual(r["return"],35-r["steps"])
    def test_metrics_structure(self):
        from pathlib import Path
        m=json.loads((Path(__file__).resolve().parents[1]/"results/benchmark.json").read_text())
        self.assertEqual(m["summary"]["q"]["n"],9);self.assertEqual(m["summary"]["random"]["n"],300)

class Http(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv=HTTPServer(("127.0.0.1",0),Handler);cls.t=threading.Thread(target=cls.srv.serve_forever,daemon=True);cls.t.start();cls.base="http://127.0.0.1:"+str(cls.srv.server_port)
    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown();cls.t.join();cls.srv.server_close()
    def post(self,body,ctype="application/json"):
        req=request.Request(self.base+"/api/train",data=json.dumps(body).encode(),headers={"Content-Type":ctype}); return request.urlopen(req)
    def test_landing(self):
        self.assertIn(b"Warehouse replay",request.urlopen(self.base).read())
    def test_entrypoint_train(self):
        presets=json.load(request.urlopen(self.base+"/api/presets")); result=json.load(self.post({"rows":presets[0]["rows"]}))
        self.assertEqual(result["optimum"],20);self.assertEqual(result["replays"]["q"]["steps"],20)
    def test_bad_input(self):
        with self.assertRaises(error.HTTPError) as caught: self.post({"rows":["too short"]})
        self.addCleanup(caught.exception.close); self.assertEqual(caught.exception.code,400)
        with self.assertRaises(error.HTTPError) as caught:self.post({}, "text/plain")
        self.addCleanup(caught.exception.close); self.assertEqual(caught.exception.code,415)
    def test_no_path_exposure(self):
        with self.assertRaises(error.HTTPError) as caught: request.urlopen(self.base+"/requirements.txt")
        self.addCleanup(caught.exception.close); self.assertEqual(caught.exception.code,404)
