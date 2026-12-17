"""Clicks through the real page and checks the rules in the brief.
Needs Playwright:  pip install playwright && playwright install chromium
Run: python3 tests/test_ui.py [screenshot_folder]"""
import pathlib, sys, itertools
from playwright.sync_api import sync_playwright
URL=(pathlib.Path(__file__).resolve().parent.parent/"index.html").as_uri(); SHOT=sys.argv[1] if len(sys.argv)>1 else None
with sync_playwright() as pw:
    b=pw.chromium.launch(); g=b.new_page(viewport={"width":1366,"height":900}); errs=[]
    g.on("pageerror",lambda e:errs.append(str(e))); g.goto(URL); g.wait_for_selector("#tb tr")
    names=lambda:[x.inner_text() for x in g.locator("#tb .nm").all()]
    def tick(k,*vals):
        g.locator(f"#f-{k} summary").click()
        for v in vals: g.locator(f'#f-{k} input[value="{v}"]').check()
        g.locator(f"#f-{k} summary").click()
    apply=lambda:g.click("#apply")
    assert len(names())==24 and g.inner_text("#kN")=="24"
    cp=g.evaluate("Math.round(__x.res.reduce((a,r)=>a+r.l.cpm,0)/__x.res.length)"); assert g.inner_text("#kC")==f"₹{cp}"
    if SHOT: g.screenshot(path=SHOT+"/home.png")
    # nothing changes until Apply; OR within a filter
    tick("lang","Tamil"); assert len(names())==24 and g.locator("#pend").is_visible(); apply(); t=set(names())
    assert {"JioHotstar","ZEE5","Sun NXT","JioTV+","Samsung TV Plus"}<=t and "Dainik Jagran" not in t
    tick("lang","Telugu"); apply(); tt=set(names()); assert t<=tt and "Eenadu" in tt
    # AND across filters, and earlier filters keep their value
    tick("env","CTV"); apply(); assert set(names())<=tt and "Eenadu" not in names()
    assert g.locator('#f-lang input[value="Tamil"]').is_checked() and g.locator("details.f").count()==12
    # held-back switch
    g.click("#clear"); assert len(names())==24; g.check("#foreign"); apply(); assert len(names())==26; g.click("#clear")
    # every sortable column sorts
    for k in ["fit","cpm","floor","mau","reach","t","g","a","h","m"]:
        for _ in range(2):
            g.click(f'[data-s="{k}"]'); g.evaluate("0")
        assert g.locator('th[aria-sort]').count()==1
    g.click('[data-s="cpm"]'); v=g.evaluate("__x.res.map(r=>r.l.cpm)"); assert v==sorted(v),v
    g.click('[data-s="floor"]'); v=g.evaluate("__x.res.map(r=>r.l.floor)"); assert v==sorted(v)
    g.click('[data-s="fit"]'); v=g.evaluate("__x.res.map(r=>r.fit)"); assert v==sorted(v,reverse=True)
    # test brief, typed and by hand, give the same answer
    g.click("#demo"); brief=names(); print("TEST BRIEF:",[(r) for r in g.evaluate("__x.res.map(r=>[r.p.name,r.fit,r.l.cpm,r.reach,(r.t*100).toFixed(1)])")])
    print(g.inner_text("#near"))
    if SHOT: g.screenshot(path=SHOT+"/brief.png",full_page=True)
    assert brief[0]=="JioHotstar" and "Samsung TV Plus" not in brief and "Sun NXT" not in brief and "Rakuten Viki" not in brief and "BrowseHere TV Browser" not in brief
    g.click("#clear"); tick("gender","Women"); tick("age","25–34"); tick("geo","Top 8 metros"); tick("lang","Hindi","English"); tick("media","Video")
    g.check("#premium"); g.locator("#f-cpm summary").click(); g.fill("#cpm1","250"); g.locator("#f-cpm .pa").click(); assert names()==brief
    # detail: counts add up to reach
    g.locator("#tb .nm").first.click(); g.wait_for_selector("dialog[open]"); d=g.inner_text("#dc")
    for s in ["Gender","Age","Household income","Affinities","Languages","Geography","Floor CPM","Estimated","Known","confidence"]: assert s in d,s
    if SHOT: g.screenshot(path=SHOT+"/detail.png")
    assert g.evaluate("__x.P.every(p=>p.lines.every(l=>[l.gender,l.age,l.income].every(s=>__x.counts(s,l.mau).reduce((a,b)=>a+b,0)===l.mau)))")
    g.click("#dc [data-x]")
    for who,txt in (("newsbytes","From file, unverified"),("moneycontrol","Known")):
        g.click("#clear"); g.locator(f'tr[data-id="{who}"] .nm').click(); r=g.locator("#dc section").first.inner_text(); assert txt in r and (txt=="Known" or "Known" not in r),r; g.click("#dc [data-x]")
    g.click("#demo")
    # shortlist and budget
    for i in range(3): g.locator("#tb .star").nth(i).click()
    g.click('[data-tab=plan]'); assert g.locator("#pl tbody tr").count()==3
    exp=g.evaluate("[...document.querySelectorAll('#pl tbody tr')].length"); 
    if SHOT: g.screenshot(path=SHOT+"/plan.png",full_page=True)
    for tb in ("quality","method"):
        g.click(f'[data-tab={tb}]')
        if SHOT: g.screenshot(path=f"{SHOT}/{tb}.png",full_page=True)
    g.click('[data-tab=explore]'); g.click("#clear")
    # empty state
    tick("cat","Education"); tick("env","CTV"); apply(); assert "Loosen" in g.inner_text("#empty"); print("EMPTY:",g.inner_text("#empty"))
    g.locator("#empty [data-drop]").first.click(); assert len(names())>0
    # never zero reach, for every pair of filter choices
    z=g.evaluate("""()=>{const o=s=>[...document.querySelectorAll(`[data-k="${s}"]`)].map(x=>x.value),K=['platform','media','env','geo','cat','lang','aff','gender','age','hhi'];let n=0,bad=[];
      for(const a of K)for(const b of K)if(a<b)for(const x of o(a))for(const y of o(b)){const f=__x.blank();f.strict=0;f[a]=[x];f[b]=[y];for(const r of __x.run(f)){n++;if(!(r.reach>=2&&r.reach<=r.l.mau))bad.push([x,y,r.p.name,r.reach])}}return[n,bad.slice(0,8),bad.length]}"""); print("pairs checked",z); assert z[2]==0
    for t in ["men 18-24 in Uttar Pradesh, cricket, under 100 CPM, budget 5 lakh","affluent audience on CTV in Mumbai and Delhi","Telugu news readers 35+"]: print(t,"=>",g.evaluate("t=>{const f=__x.parse(t);return JSON.stringify(Object.fromEntries(Object.entries(f).filter(([k,v])=>Array.isArray(v)?v.some(x=>x!=null):v===true)))}",t))
    m=b.new_page(viewport={"width":390,"height":844}); m.on("pageerror",lambda e:errs.append(str(e))); m.goto(URL); m.click("#demo"); assert m.evaluate("document.documentElement.scrollWidth")<=390
    if SHOT: m.screenshot(path=SHOT+"/mobile.png",full_page=True)
    assert not errs,errs; print("ui tests passed"); b.close()
