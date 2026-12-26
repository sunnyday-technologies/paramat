"""In-memory synthetic fixtures only. Never place these in measurements/."""
from pathlib import Path
import base64
from hashlib import sha1, sha256
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from trial import GEOMETRY, HASHES, Invalid, LIMIT, RIGHTS, SOURCES, decode, evaluate
from intake import contribution, summary_text


def h(s):
    return sha256(s.encode()).hexdigest()


def build(group=1, number=1):
    name = f"build-{group}-{number}"
    data = dict(schema="paramat-ab-v1", build=name, attribution=f"lab-{group}",
                brand="sample", grade="test-grade", protocol="mock-v1", condition="as-received",
                geometry_sha256=dict(GEOMETRY), license="CC-BY-4.0", planned_pairs=2, build_axis="x",
                walls=3, infill_permille=500, layer_um=150, nozzle_um=400, attempts=[])
    data.update({k:True for k in RIGHTS})
    data.update({k:f"{k}-{group}" for k in SOURCES})
    data.update({k:h(k+name) for k in HASHES})
    for arm in ["A", "B"]:
        for repeat in (1,2):
            key=f"test{group}b{number}-{arm.lower()}{repeat}"
            data["attempts"].append(dict(arm=arm, repeat=repeat, specimen=key,
                status="valid", mode="mixed", slip_observed=False,
                fracture_x_um=-11000 if arm=="A" else 10000, location_uncertainty_um=50,
                peak_force_millinewtons=600000, width_um=10000, thickness_um=3200,
                evidence_sha256=h(key)))
    return data


def files(*entries):
    return {"measurements/"+r.get("build","build-1-1")+".json":json.dumps(r).encode() for r in entries}


def campaign(n=4):
    return [build(i,j) for i in range(n) for j in range(2)]


class Checks(unittest.TestCase):
    def reject(self, *entries):
        with self.assertRaises(Invalid):
            evaluate(files(*entries))

    def test_summary_below_gate(self):
        page = summary_text(evaluate({}))
        self.assertIn("insufficient_data", page)
        self.assertIn("No estimate", page)
        self.assertNotIn("Brier score", page)

    def test_summary_above_gate(self):
        page = summary_text(evaluate(files(*campaign())))
        self.assertIn("exploratory_review_only", page)
        self.assertIn("Brier score", page)
        self.assertIn("A 0.00%, B 100.00%", page)
        self.assertNotIn("build-0-1", page)
        self.assertNotIn("lab-0", page)

    def test_template(self):
        template=json.loads(Path(__file__).with_name("blank.json").read_text(encoding="ascii"))
        self.assertEqual(set(template),set(build()))
        self.assertEqual(template["geometry_sha256"],GEOMETRY)
        self.assertEqual(set(template["attempts"][0]),set(build()["attempts"][0]))
        self.assertTrue(all(template[k] is False for k in RIGHTS))
        with self.assertRaises(Invalid):
            decode("measurements/test.json",json.dumps(template).encode())

    def test_empty(self):
        self.assertIsNone(evaluate({})["benchmark"])

    def test_stage(self):
        self.assertEqual(evaluate(files(build()))["status"],"insufficient_data")

    def test_rights(self):
        for field in RIGHTS:
            for value in [False,"true",1,None]:
                entry=build()
                entry[field]=value
                self.reject(entry)
        self.reject(dict(build(),license="private"))

    def test_strict_schema(self):
        for field in build():
            entry=build()
            del entry[field]
            self.reject(entry)
        for grade in [False, "https://example.invalid", "=1+1", "name@example.invalid",
                      "two\nlines", "..", "x/y", "::notice::", "a"*110]:
            self.reject(dict(build(),grade=grade))
        self.reject(dict(build(), link="url"))
        self.reject(dict(build(),geometry_sha256={"A":GEOMETRY["B"],"B":GEOMETRY["A"]}))
        self.reject(dict(build(),infill_permille=True))

    def test_bytes(self):
        path, raw = next(iter(files(build()).items()))
        for value in [raw+b" "*(LIMIT+1),b"[",b"\xff",b'{"build":"duplicate",'+raw[1:]]:
            with self.assertRaises(Invalid):
                decode(path, value)
        for bad in ["measurements/a.py", "measurements/../x.json","measurements/other.json"]:
            with self.assertRaises(Invalid):
                decode(bad,raw)

    def test_pairs(self):
        b=build()
        b["attempts"].pop()
        self.reject(b)
        b=build()
        b["attempts"][0]["repeat"]=2
        self.reject(b)

    def test_bad_readings(self):
        for field,value in [("fracture_x_um",68001),("slip_observed",True),
                            ("peak_force_millinewtons",0),("location_uncertainty_um",-1),
                            ("thickness_um",None),("arm","step"),("width_um",False)]:
            b=build()
            b["attempts"][0][field]=value
            self.reject(b)

    def test_dedup(self):
        for key in ["specimen","evidence_sha256"]:
            a,b=build(),build(1,2)
            b["attempts"][1][key]=a["attempts"][0][key]
            self.reject(a,b)

    def test_negative_invalid_and_edges(self):
        b=build()
        b["attempts"][0]["fracture_x_um"]=-10000
        b["attempts"][2].update(status="slip",slip_observed=True)
        b["attempts"][3].update(status="print_failure",slip_observed=None,fracture_x_um=None,
            location_uncertainty_um=None,peak_force_millinewtons=None,width_um=None,thickness_um=None)
        arms=evaluate(files(b))["arms"]
        self.assertEqual(arms["A"]["central"],1)
        self.assertEqual(arms["A"]["boundary_sensitive"],1)
        self.assertEqual(arms["B"]["central"],0)
        self.assertEqual(arms["B"]["planned"],2)
        self.assertEqual(arms["B"]["outcomes"]["slip"],1)
        self.assertEqual(arms["B"]["outcomes"]["print_failure"],1)

    def test_holdout_gate(self):
        self.assertIsNone(evaluate(files(*campaign(3)))["benchmark"])
        self.assertIsNone(evaluate(files(*campaign()[:-1]))["benchmark"])
        rows=campaign()
        for r in rows[:2]:
            for a in r["attempts"][:2]:
                a["status"]="trace_lost"
        self.assertIsNone(evaluate(files(*rows))["benchmark"])

    def test_leakage(self):
        for key in (*SOURCES,*HASHES,"attribution"):
            rows=campaign()
            rows[0][key]=rows[2][key]
            rows[3]["report_sha256"]=rows[4]["project_sha256"]
            out=evaluate(files(*rows))
            self.assertEqual(out["components"],2)
            self.assertIsNone(out["benchmark"])

    def test_separation(self):
        rows=campaign()
        result=evaluate(files(*rows))
        self.assertEqual(result,evaluate(files(*reversed(rows))))
        self.assertFalse(result["promotion"])
        self.assertNotIn("test-grade",json.dumps(result))
        self.assertEqual(result["benchmark"]["arm_specific_brier"],0)
        self.assertEqual(result["benchmark"]["shape_blind_brier"],.25)
        self.assertEqual(result["benchmark"]["delta_b_minus_a"],1)
        # Reverse the entire first source. Its fold must miss by exactly 1.
        for row in rows[:2]:
            for a in row["attempts"]:
                a["fracture_x_um"]=0 if a["arm"]=="A" else 12000
        out=evaluate(files(*rows))["benchmark"]
        self.assertEqual(out["worst_arm_model_fold_brier"],1)
        self.assertAlmostEqual(out["arm_specific_brier"],1/3)
        self.assertEqual(out["delta_b_minus_a"],.5)

    def test_failed_attempts_count(self):
        rows=campaign()
        for row in rows:
            row["attempts"][2]["status"]="cancelled"
        result=evaluate(files(*rows))
        self.assertEqual(result["benchmark"]["central_yield_by_arm"]["B"],.5)

    def test_untrusted_tree(self):
        a,b,c,d=("a"*40,"b"*40,"c"*40,"d"*40)
        path,raw=next(iter(files(build()).items()))
        oid=sha1(b"blob %d\0"%len(raw)+raw).hexdigest()
        old=dict(path="README.md",sha="e"*40,type="blob",mode="100644",size=42)
        item=dict(path=path,sha=oid,type="blob",mode="100644",size=len(raw))
        calls=[]
        def attempt(new,truncated=False,rawbytes=raw):
            calls.clear()
            def fetch(url,limit):
                calls.append(url)
                return {"commits/"+a:dict(sha=a,tree={"sha":c}),
                        "commits/"+b:dict(sha=b,tree={"sha":d}),
                        "trees/"+c+"?recursive=1":dict(sha=c,truncated=False,tree=[old]),
                        "trees/"+d+"?recursive=1":dict(sha=d,truncated=truncated,tree=new),
                        "blobs/"+oid:dict(sha=oid,encoding="base64",content=base64.b64encode(rawbytes).decode("ascii"))}[url]
            return contribution(a,b,fetch)
        self.assertEqual(attempt([old,item]),(path,raw))
        for altered in [[item],[old],[old,item,item],[old,dict(item,mode="120000")],
                        [old,dict(item,path=".github/workflows/other.yml")],
                        [old,dict(item,size=LIMIT+1)],[dict(old,size=99),item]]:
            with self.assertRaises(Invalid):
                attempt(altered)
            self.assertFalse(any(c.startswith("blobs/") for c in calls))
        with self.assertRaises(Invalid):
            attempt([old,item],truncated=True)
        with self.assertRaises(Invalid):
            attempt([old,item],rawbytes=b"bad")


if __name__ == "__main__":
    unittest.main()
