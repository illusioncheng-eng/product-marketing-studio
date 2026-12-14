import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/"skills/product-marketing-studio/scripts"),str(ROOT/"tools")]
import launch as app
import package

class StudioTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.sample={"name":"随行样品杯","model":"Demo-9","variant":"360 mL"}
        self.cid=app.create(self.root,self.sample)["id"]
        self.live={"product_id":"0001","sku":"V-1","source":"演示商品详情","channel":"消费者",
                   "status":"在售","checked_on":app.today(),"price":"129.90","stock":12}

    def test_price(self):
        v=app.price(dict(cost=85,fixed=5,fee_pct=5,target_pct=20,candidates=[109,129],peers=[119,129,132]))
        self.assertEqual((v["break_even"],v["target_floor"],v["peer_median"]),("94.74","120.00","129.00"))
        self.assertEqual([t["meets_target"] for t in v["candidates"]],[False,True])
        self.assertEqual(v["candidates"][1]["contribution"],"32.55")
        self.assertEqual(app.price({"cost":1,"target_pct":3})["target_floor"],"1.04")

    def test_bad_price(self):
        for data in ({"cost":-1},{"cost":"NaN"},{"fee_pct":85},{"candidates":[0]},{"cost":True},{"cost":1,"extra":"x"}):
            with self.assertRaises(ValueError):app.price({"target_pct":15,"cost":6,**data})

    def test_dedup(self):
        self.assertEqual(app.create(self.root,self.sample)["id"],self.cid)
        self.assertNotEqual(app.create(self.root,dict(self.sample,channel="员工"))["id"],self.cid)
        self.assertNotEqual(app.create(self.root,dict(self.sample,separate=True))["id"],self.cid)
        self.assertEqual(len(app.search(self.root,"demo9")),3)

    def test_without_sku(self):
        self.assertEqual(app.create(self.root,{"name":"夏日样品"})["stage"],"plan")
        app.advance(self.root,self.cid,"teaser",{})
        row=app.read(self.root,self.cid)
        self.assertTrue(app.assess(row,"360 mL 翻盖杯，陪你走到下一站。")["checked"])
        for w in ("已上架","售价 129.90","￥ 129","下单","仅剩3件","库存 12","BUY NOW","员工专享"):
            with self.assertRaises(ValueError,msg=w):app.assess(row,w)
        with self.assertRaises(ValueError):app.assess(row,"",with_code=True)
        with self.assertRaises(ValueError):app.advance(self.root,self.cid,"repeat",self.live)

    def test_evidence(self):
        for change in ({"status":"未上架"},{"channel":"员工"},{"price":-1},{"stock":0},{"checked_on":"2001-01-01"},
                       {"source":"待确认"},{"source":"内部价"},{"source":"密码"},{"source":"https://example.invalid"},
                       {"code_product_id":"other","code_sha256":"f"*64},{"cost":5}):
            with self.assertRaises(ValueError,msg=change):app.advance(self.root,self.cid,"live",dict(self.live,**change))
        self.assertEqual(len(list((self.root/self.cid).glob("*.json"))),1)

    def test_binding(self):
        app.advance(self.root,self.cid,"live",dict(self.live,code_product_id="0001",code_sha256="f"*64))
        row=app.read(self.root,self.cid)
        self.assertTrue(app.assess(row,"到手价 129.90 元，库存 12 件",["129.90"],True,"f"*64)["checked"])
        for change in ({"text":"售价 129.99"},{"text":"现货，仅剩2件"},{"text":"有货","channel":"员工"},
                       {"text":"选购","with_code":True,"code_hash":"d"*64}):
            with self.assertRaises(ValueError,msg=change):app.assess(row,**change)
        for change in ({"sku":"V-2"},{"product_id":"0002"}):
            with self.assertRaises(ValueError):app.advance(self.root,self.cid,"repeat",dict(self.live,**change))
        with patch.object(app,"today",return_value="2001-01-01"):
            with self.assertRaises(ValueError):app.assess(row,"立即购买")
        app.advance(self.root,self.cid,"repeat",dict(self.live,stock=None))
        with self.assertRaises(ValueError):app.assess(app.read(self.root,self.cid),"有货")
        app.advance(self.root,self.cid,"paused",{})
        self.assertNotIn("listing",app.read(self.root,self.cid))
        self.assertEqual(app.search(self.root,"0001")[0]["id"],self.cid)
        self.assertEqual(len(list((self.root/self.cid).glob("*.json"))),4)

    def test_safety(self):
        with self.assertRaises(ValueError):app.read(self.root,"../../anything")
        with self.assertRaises(ValueError):app.create(self.root,dict(self.sample,cost=5))
        with self.assertRaises(ValueError):app.cli(["--library",str(ROOT/"skills/product-marketing-studio/data"),"find"])
        with self.assertRaises(ValueError):app.create(self.root,{"name":"采购价"})

    def test_exports(self):
        first=package.build(self.root/"a")
        self.assertEqual(first,package.build(self.root/"b"))
        for name,body in first.items():
            if not name.endswith(".zip"):continue
            with zipfile.ZipFile(io.BytesIO(body)) as z:
                self.assertIsNone(z.testzip())
                files=z.namelist()
                self.assertEqual(len([n for n in files if n.endswith("SKILL.md")]),1)
                self.assertFalse(any("../" in n or n.startswith("/") or "__pycache__" in n for n in files))
                self.assertNotIn(self.cid.encode(),b"".join(z.read(f) for f in files))
                if "doubao" in name:
                    self.assertEqual(json.loads(z.read("plugin.json"))["name"],package.NAME)
                    self.assertEqual(json.loads(z.read("project.json"))["publicationType"],name[:-4].split("-")[-1].upper())
                    self.assertIn("skills/"+package.NAME+"/SKILL.md",files)

if __name__=="__main__":unittest.main()
