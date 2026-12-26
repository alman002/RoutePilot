"""Optional end-to-end check. Requires developer-only Playwright + Chromium."""
import argparse
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
    p=argparse.ArgumentParser();p.add_argument("--url",default="http://127.0.0.1:8775");p.add_argument("--screenshot",type=Path);args=p.parse_args()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
        page=browser.new_page(viewport={"width":1360,"height":920},device_scale_factor=1)
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(args.url);page.wait_for_function("document.querySelector('#steps').textContent === '20'")
        for _ in range(14):page.get_by_role("button",name="Step +1").click()
        assert page.locator("#seek").input_value()=="14"
        if args.screenshot:page.screenshot(path=str(args.screenshot),full_page=True)
        page.select_option("#policy","random");assert page.locator("#steps").inner_text()=="100"
        page.get_by_role("button",name="Play replay").click();page.wait_for_function("Number(document.querySelector('#seek').value)>0");page.locator("#play").click()
        page.select_option("#layout","1");page.wait_for_function("document.querySelector('#floorLabel').textContent==='Warehouse B'")
        page.locator("#edit").click();page.get_by_role("button",name="Toggle A1 floor",exact=True).click()
        page.locator("#apply").click();page.wait_for_function("document.querySelector('#floorLabel').textContent==='Custom floor'")
        page.set_viewport_size({"width":390,"height":844})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert not errors,errors
        browser.close()
    print("UI OK: replay, comparison, editor/retrain, mobile overflow, no page exceptions.")
if __name__=="__main__":main()
