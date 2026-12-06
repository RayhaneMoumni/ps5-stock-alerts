import json,sys
from sites import TARGETS
from parsers import *
cfg=json.load(open("config.json"))
for t in TARGETS:
    if t["kind"]=="boulanger_list":
        try:
            r=fetch(t["url"]); print("boulanger_list", boulanger_discover(r,{"1231149","1230556"}))
        except Exception as e: print("boulanger_list ERR",e)
        continue
    try:
        r=fetch(t["url"],t["kind"]); offs=PARSERS[t["kind"]](r,0)
        print(f'{t["site"]:20}{t["model"]:9}', [(o["key"],o["in_stock"],o["price"],o["seller"]) for o in offs])
    except Exception as e:
        print(f'{t["site"]:20}{t["model"]:9} ERR {type(e).__name__}: {e}')
