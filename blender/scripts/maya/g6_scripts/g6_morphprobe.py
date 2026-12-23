#!/usr/bin/env python3
"""Read-only: load a route, pose each clip like g5_tight, report morph influences on char_maya."""
import asyncio, os, json, sys
sys.path.insert(0, os.path.dirname(__file__))
from playwright.async_api import async_playwright
src=open(os.path.join(os.path.dirname(__file__),'g5_tight.py')).read().split('async def main')[0]
exec(src)
async def m():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--use-gl=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
        tag,route=ROUTES[0]
        pg=await (await b.new_context(viewport={"width":1280,"height":800})).new_page()
        await pg.goto(BASE+"index.html?maya="+route)
        await pg.wait_for_function("window.__cc && __cc.valerie() && __cc.hook()", timeout=120000)
        if not await pg.evaluate("document.getElementById('btn-adult').textContent.endsWith('ON')"):
            await pg.click("#btn-adult"); await pg.wait_for_timeout(200); await pg.click("#adult-yes")
        await pg.wait_for_function("__cc.valerie().userData && __cc.valerie().userData.mayaFile", timeout=120000)
        await pg.wait_for_timeout(500)
        for pose in ('idle','aim','walk'):
            await pg.evaluate(f"{POSE}('{pose}')"); await pg.wait_for_timeout(int(os.environ.get('PWAIT','900')))
            r=await pg.evaluate("(()=>{let o=null; __cc.valerie().traverse(n=>{ if(n.isMesh&&n.morphTargetDictionary&&n.name==='char_maya') o={d:n.morphTargetDictionary,i:Array.from(n.morphTargetInfluences)}; }); return o;})()")
            print('MORPH',pose,json.dumps(r))
        await b.close()
asyncio.run(m())
