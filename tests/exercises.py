"""Translate and replay every Chapter VII exercise on the production CPU."""
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import era_exercises as ex

def run(key,d=None,v="standard"):
    with tempfile.TemporaryDirectory() as tmp:
        report=ex.build(key,ex.dataset(key,v) if d is None else d,Path(tmp),sys.argv[1],v)
        assert len(report["runs"])==3 and report["memory"]["peak_halves"]<=2048
        for name in report["memory"]["modules"]:
            path=Path(tmp)/name
            assert (path/"program.umt").read_bytes()==(path/"native.umt").read_bytes()
        return report["decoded"],report["printer"]

baseline={}
for key in ex.IDS[:14]:
    for variant in ex.variants(key):
        got=run(key,v=variant)
        if variant=="standard":baseline[key]=got
        elif variant!="literal":assert got==baseline[variant if key=="E08" else key]
    print(key,"passed",flush=True)
for x in (-2,0,1,2):
    run("E01",{"x":x},"switch")
run("E07",{"values":[],"epsilon":1})
run("E07",{"values":[-4,2],"epsilon":1})
for n in (0,1,13):run("E11",{"n":n})
for n,m in ((0,0),(7,7),(37,18)):run("E12",{"n":n,"m":m})
for x in ("-3/4",0,"1/4"):
    for key in ("E13","E14"):
        run(key,dict(ex.dataset(key,"standard"),x=x))
