#!/usr/bin/env python3
"""30 messy rows -> clean properties with every planning field, its method and its confidence.

Nothing here is measured audience data. Every split = a stated baseline + named adjustments,
and the same steps are written into `method` so the UI can show the working.
Standard library only.  Run:  python3 src/build_data.py
"""
import csv, json, pathlib, re, statistics
ROOT = pathlib.Path(__file__).resolve().parent.parent

SRC = {  # public sources actually consulted (Dec 2026)
 "ormax_ctv": ["Ormax OTT Audience Report 2025: CTV numbers", "https://www.ormaxmedia.com/insights/stories/indias-ctv-growth-story-in-numbers.html"],
 "ormax26": ["Ormax 2026: 664.9M online video users, 206.9M CTV (THR India)", "https://www.hollywoodreporterindia.com/features/insight/indias-ott-universe-crosses-665-million-users-paid-subscriptions-jump-16-percent-report"],
 "ficci": ["FICCI-EY on microdrama audiences (MediaNews4U, Mar 2026)", "https://www.medianews4u.com/indias-microdrama-market-set-to-grow-50-annually-driven-by-tier-ii-iii-adoption-ai-production-and-upi-autopay-payments-ficci-ey-report/"],
 "kantar": ["Kantar Media Compass Q3 2026 on microdrama (e4m)", "https://www.exchange4media.com/digital-news/microdrama-reaches-76-mn-indians-new-media-touchpoint-kantar-160846.html"],
 "hotstar_mau": ["JioHotstar 440M monthly users (e4m, Oct 2026)", "https://www.exchange4media.com/media-tv-news/jiostar-reports-10-revenue-growth-in-q2-jiohotstar-reaches-440-million-monthly-users-159688.html"],
 "zee5_lang": ["ZEE5 languages (Wikipedia)", "https://en.wikipedia.org/wiki/ZEE5"],
 "zee5_mix": ["ZEE5: six non-Hindi languages are about half of viewing (Mint)", "https://pressreader.com/india/mint-delhi/20240726/281921663300100"],
 "zee5_gender": ["ZEE5 gender split 66.4% male (Sci-Tech Today)", "https://www.sci-tech-today.com/stats/zee5-statistics/"],
 "sun": ["Sun NXT (Wikipedia)", "https://en.wikipedia.org/wiki/Sun_NXT"],
 "jiotv": ["JioTV+ product page (Jio)", "https://www.jio.com/jiohome/services/jiotvplus/"],
 "jiotv_faq": ["JioTV+ is a TV app, JioTV is the phone app (Jio FAQ)", "https://www.jio.com/help/faq/jiofiber/set-top-box/ott-apps/how-is-jiotv-different-from-jiotv-app-on-smartphone"],
 "samsung": ["Samsung TV Plus India: 180+ channels, 14 languages (Samsung)", "https://news.samsung.com/in/from-kapil-sharma-to-khatra-khatra-khatra-samsung-tv-plus-brings-kings-of-comedy-to-free-streaming"],
 "xiaomi": ["Xiaomi TV+ on Xiaomi TVs in India (Fone Arena)", "https://www.fonearena.com/blog/475828/xiaomi-qled-tv-x-pro-series-2026-75-price-india-features.html"],
 "xiaomi_lang": ["PatchWall+: 15 languages, 200 live channels (Digit)", "https://www.digit.in/news/tvs/xiaomi-smart-tv-a-launched-in-india-68531.html"],
 "coolita": ["Coolita TVs in India: Croma, Thomson, Panasonic, Lloyd, Itel (DTVE)", "https://digitaltveurope.com/2023/10/27/indias-qyou-media-fast-channels-launch-on-coolita"],
 "tcl": ["Atrangii's Hindi channel on TCL and others (Manifest)", "https://www.manifest-media.in/media-/220725/atrangii-goes-live-on-lg-and-xiaomi-smart-tvs-with-fast-channels-powe.html"],
 "browsehere": ["BrowseHere is a TV web browser (TCL support)", "https://support.tcl.com/en_US/browsehere-on-tcl-google-tv"],
 "movieark": ["MovieArk store data: about 2M installs, package com.tcl.movieark (AppGoblin)", "https://appgoblin.info/apps/com.tcl.movieark/keywords"],
 "viki": ["Rakuten Viki (Wikipedia)", "https://en.wikipedia.org/wiki/Rakuten_Viki"],
 "plex": ["Plex India App Store listing", "https://apps.apple.com/in/app/plex/id383457673"],
 "soda": ["Soda Reels App Store languages include Hindi and Bengali", "https://apps.apple.com/gb/app/id6758488784"],
 "dramabox": ["DramaBox in India's microdrama market (Storyboard18)", "https://www.storyboard18.com/how-it-works/indias-micro-drama-boom-a-new-battleground-for-ott-gaming-and-international-players-80984.htm"],
 "mc": ["Moneycontrol 44.86M, Comscore March 2026 (NewsBytes)", "https://www.newsbytesapp.com/news/business/moneycontrol-tops-comscore-march-2026-business-rankings-with-4486-million-visitors/tldr"],
 "newsbytes": ["NewsBytes claims about 17M monthly users (Inc42)", "https://inc42.com/buzz/from-media-to-saas-play-how-newsbytes-aims-to-help-businesses-automate-content-production/"],
 "newsbytes_sr": ["NewsBytes about 1.15M visits in Sept 2025 (Semrush)", "https://ja.semrush.com/website/newsbytesapp.com/overview"],
 "newsbytes_lang": ["NewsBytes publishes in English and Hindi (Muck Rack)", "https://muckrack.com/media-outlet/newsbytesapp"],
 "cricbuzz": ["Cricbuzz languages (Wikipedia)", "https://en.wikipedia.org/wiki/Cricbuzz"],
 "aajtak": ["Aaj Tak web and app audience (MediaNews4U, 2020)", "https://www.medianews4u.com/aajtak-in-tops-hindi-news-space-across-digital-platforms/"],
}

# ---------- baselines ----------
BASE = {  # male % of known gender | age 18-24..55+ | income Premium..Value | top-8-metro share | unknown gender
 "OTT":   dict(male=59, age=[32,31,19,11,7],  inc=[9,18,32,26,15],  metro=22, unk=5,
    g="59% male, the overall OTT audience in Ormax 2025", gs="ormax_ctv"),
 "CTV":   dict(male=61, age=[20,30,25,15,10], inc=[20,29,31,14,6],  metro=31, unk=10,
    g="61% male, the CTV audience in Ormax 2025", gs="ormax_ctv"),
 "MICRO": dict(male=70, age=[46,31,15,6,2],   inc=[4,12,31,32,21],  metro=19, unk=9,
    g="70% male, India microdrama audience per FICCI-EY", gs="ficci"),
 "WEB":   dict(male=63, age=[24,30,22,14,10], inc=[12,21,32,22,13], metro=21, unk=12,
    g="63% male, our assumption for Indian news and info sites", gs=None),
}
BASE_NAME = {"OTT":"OTT baseline","CTV":"connected TV baseline","MICRO":"microdrama baseline","WEB":"web baseline"}
# ---------- adjustments: label, male points, age multipliers, income multipliers, metro points ----------
T = {
 "cricket":   ("cricket-only content", 14, [1.15,1.15,.95,.85,.75], [1.15,1.15,1,.9,.8], 3),
 "sportmix":  ("live cricket in the mix", 2, [1.05,1.05,1,.95,.9], [1.15,1.08,1,.94,.88], 0),
 "serials":   ("TV serials and family drama", -4, [.8,.95,1.15,1.25,1.25], [.9,1,1.05,1.05,1], 0),
 "zeemix":    ("daily-soap and small-town viewing", -1, [.9,.97,1.08,1.1,1.1], [.85,.95,1.05,1.06,1.02], 0),
 "hindinews": ("Hindi news", 7, [.8,.95,1.1,1.2,1.3], [.55,.8,1.08,1.2,1.2], -5),
 "ennews":    ("English news", 2, [.9,1.15,1.05,.95,1], [1.8,1.4,.95,.55,.3], 18),
 "lifestyle": ("strong lifestyle and entertainment sections", -5, [1.1,1.05,1,.9,.85], [1.05,1.05,1,.95,.95], 1),
 "finance":   ("markets and personal finance", 12, [.55,1.15,1.35,1.15,1.1], [2.2,1.6,.85,.4,.2], 17),
 "exam":      ("school exam prep (students and parents, 18+ only)", -11, [2.3,.45,1.05,.45,.1], [.8,1.05,1.2,1,.7], 1),
 "south":     ("South Indian films and serials", -3, [.85,1,1.1,1.15,1.1], [1.15,1.15,1.02,.85,.7], 1),
 "print":     ("readers carried over from a regional newspaper", 4, [.65,.9,1.15,1.35,1.5], [.85,1,1.08,1.05,.95], 2),
 "hyper":     ("district-level UP and Bihar news", 2, [1.15,1.02,.95,.9,.85], [.75,.85,1,1.15,1.25], -5),
 "romance":   ("romance-led stories", -11, [.95,1.08,1.1,.9,.8], [1.1,1.1,1.02,.95,.9], 1),
 "action":    ("revenge and action stories", 3, [1.1,1,.85,.8,.7], [.85,.92,1,1.05,1.1], -1),
 "lowend":    ("small app found mainly on budget Android phones", -4, [1.02,.97,1,1.1,1.2], [.7,.8,.97,1.1,1.15], -2),
 "asian":     ("Korean and Asian drama", -31, [1.4,1.2,.6,.4,.3], [1.6,1.45,1,.55,.35], 16),
 "selfhost":  ("media-server hobbyists", 18, [.8,1.3,1.15,.7,.5], [2.4,1.6,.8,.35,.15], 22),
 "premiumtv": ("owners of higher-priced TVs", -2, [.75,.98,1.15,1.15,1.1], [1.75,1.25,.8,.45,.3], 13),
 "valuetv":   ("owners of entry-price TVs", 3, [1.15,1,.95,.95,.95], [.4,.75,1.25,1.5,1.5], -9),
 "midtv":     ("owners of mid-price TVs", 1, [1.2,1.12,.95,.8,.75], [.75,1.08,1.15,1.05,.85], 0),
 "bigtv":     ("owners of large-screen value-for-money TVs", 0, [.95,1.1,1.08,.95,.85], [1.05,1.2,1.02,.75,.55], 3),
 "fibre":     ("home-broadband households", -2, [.9,1.02,1.1,1.05,1], [1.12,1.15,1,.75,.5], 4),
 "stb":       ("set-top box as the household's main TV", -3, [.82,.92,1.1,1.2,1.3], [.85,1,1.08,1.05,1], -3),
 "freefilm":  ("free older films", 4, [.95,1,1,1.05,1.1], [.8,.95,1.08,1.12,1.1], -2),
 "browse":    ("web browsing on the TV", 8, [1.35,1.1,.85,.75,.6], [.85,1,1.08,1.08,1], -1),
 "bigscreen": ("the big-screen subset of the app's users", 0, [.97,1,1.03,1,1], [1.1,1.08,1,.85,.75], 2),
 "snack":     ("short-read tech, auto and entertainment news", 3, [1.4,1.2,.8,.6,.45], [1,1.1,1.03,.92,.85], 5),
}

# ---------- geography ----------
LANGS = ["Hindi","English","Tamil","Telugu","Kannada","Malayalam","Bengali","Marathi","Gujarati","Punjabi","Odia","Bhojpuri"]
METROS = ["Delhi NCR","Mumbai","Bengaluru","Hyderabad","Chennai","Kolkata","Pune","Ahmedabad"]
# [internet users, millions (our planning weights), {language: % of viewing/reading}]
METRO = {
 "Delhi NCR":(28,dict(Hindi=78,English=17,Punjabi=4,Bengali=1)), "Mumbai":(20,dict(Hindi=48,English=18,Marathi=26,Gujarati=8)),
 "Bengaluru":(13,dict(Kannada=38,English=24,Hindi=12,Tamil=12,Telugu=11,Malayalam=3)), "Hyderabad":(11,dict(Telugu=64,Hindi=18,English=18)),
 "Chennai":(10,dict(Tamil=74,English=18,Telugu=5,Hindi=2,Malayalam=1)), "Kolkata":(12,dict(Bengali=62,Hindi=24,English=14)),
 "Pune":(7,dict(Marathi=52,Hindi=32,English=16)), "Ahmedabad":(7,dict(Gujarati=62,Hindi=29,English=9))}
STATE = {
 "Uttar Pradesh":(110,dict(Hindi=94,English=3,Bhojpuri=3)), "Bihar":(55,dict(Hindi=86,Bhojpuri=12,English=2)),
 "Madhya Pradesh":(45,dict(Hindi=96,English=4)), "Rajasthan":(45,dict(Hindi=96,English=4)), "Haryana":(17,dict(Hindi=90,English=5,Punjabi=5)),
 "Punjab":(20,dict(Punjabi=55,Hindi=36,English=9)), "Maharashtra":(65,dict(Marathi=62,Hindi=33,English=5)), "Gujarat":(42,dict(Gujarati=68,Hindi=28,English=4)),
 "West Bengal":(50,dict(Bengali=82,Hindi=14,English=4)), "Odisha":(23,dict(Odia=74,Hindi=20,English=6)), "Tamil Nadu":(45,dict(Tamil=92,English=8)),
 "Karnataka":(38,dict(Kannada=78,Hindi=10,English=7,Telugu=5)), "Kerala":(28,dict(Malayalam=86,English=11,Tamil=3)), "Telangana":(20,dict(Telugu=85,Hindi=10,English=5)),
 "Andhra Pradesh":(33,dict(Telugu=95,English=5)), "Jharkhand":(18,dict(Hindi=88,Bengali=7,English=5)), "Chhattisgarh":(16,dict(Hindi=96,English=4)),
 "Uttarakhand, HP and J&K":(18,dict(Hindi=90,English=10)), "North East":(25,dict(English=32,Hindi=40,Bengali=28))}
METRO_STATE = {"Mumbai":"Maharashtra","Pune":"Maharashtra","Bengaluru":"Karnataka","Hyderabad":"Telangana","Chennai":"Tamil Nadu","Kolkata":"West Bengal","Ahmedabad":"Gujarat"}

def spread(table, langs, boost):
    w = {}
    for a,(n,mix) in table.items():
        s = sum(mix.values())
        w[a] = boost.get(a,1) * sum(share * n*mix.get(l,0)/s / sum(nn*m.get(l,0)/sum(m.values()) for nn,m in table.values())
                                    for l,share in langs.items() if any(m.get(l) for _,m in table.values()))
    t = sum(w.values()); return {a:x/t for a,x in w.items()}

def lr(parts, total=100):   # largest-remainder rounding, so shares always add up exactly
    s=sum(parts); raw=[p*total/s for p in parts]; out=[int(x) for x in raw]
    for i in sorted(range(len(raw)), key=lambda i: out[i]-raw[i])[:total-sum(out)]: out[i]+=1
    return out

# ---------- properties ----------
K,E_="known","estimated"
P=[]
def prop(**k): P.append(k)
def line(label, rows, env, plat, media, base, traits, aff, premium, conf="Medium", **k):
    return dict(label=label, rows=rows, env=env, plat=plat, media=media, base=base, traits=traits, aff=aff, premium=premium, conf=conf, **k)

MOB=["Android","iOS"]
prop(id="jiohotstar", name="JioHotstar", owner="JioStar", cats=["Entertainment","Sports","Regional","Kids"],
 langs=dict(Hindi=46,English=9,Tamil=9,Telugu=10,Kannada=5,Malayalam=5,Bengali=5,Marathi=5,Gujarati=2,Punjabi=1,Odia=1,Bhojpuri=2), lconf="Medium",
 lnote="Multi-language library plus multi-language cricket feeds. Mix weighted by market size and language strength.", src=["hotstar_mau"],
 lines=[line("Mobile and web app",[1],["OTT","App"],MOB+["Web"],["Video","Display"],"OTT",["serials","sportmix"],{"Cricket fans":52,"Movie buffs":44,"Drama and serial fans":41,"Young parents":19,"Auto intenders":14},True),
        line("Connected TV",[12],["CTV","OTT"],["CTV/Smart TV"],["Video"],"CTV",["serials","sportmix","bigscreen"],{"Cricket fans":58,"Movie buffs":49,"Drama and serial fans":43,"Young parents":29,"Auto intenders":21},True)],
 mau=("Medium","As listed. JioStar reported about 440M average monthly users in Oct 2026, so 350M is on the safe side."), note="Largest reach in the file. The TV row is a screen of the same service, so the two audiences are never added together.")
prop(id="zee5", name="ZEE5", owner="Zee Entertainment", cats=["Entertainment","Regional","News","Kids"],
 langs=dict(Hindi=44,English=2,Tamil=11,Telugu=12,Kannada=8,Malayalam=5,Bengali=7,Marathi=7,Gujarati=1,Punjabi=1,Odia=1,Bhojpuri=1), lconf="High",
 lnote="12 languages are published. Mix set so the six main non-Hindi languages are about half of viewing, as ZEE5 has said.", src=["zee5_lang","zee5_mix","zee5_gender"],
 lines=[line("Mobile and web app",[4],["OTT","App"],MOB+["Web"],["Video","Display"],"OTT",["serials","zeemix"],{"Drama and serial fans":54,"Movie buffs":46,"Regional cinema fans":38,"Young parents":20,"Music lovers":15},True,anchor=(66.4,"zee5_gender","a published 66% male figure")),
        line("Connected TV",[19],["CTV","OTT"],["CTV/Smart TV"],["Video"],"CTV",["serials","zeemix","bigscreen"],{"Movie buffs":53,"Drama and serial fans":51,"Regional cinema fans":36,"Young parents":30,"Auto intenders":17},True)],
 mau=("Medium","As listed. Lower than the 119–130M that has been reported for ZEE5, so treated as a careful figure."), note="Strong serials and films in both Hindi and regional languages.")
prop(id="jiotvplus", name="JioTV+", owner="Jio Platforms", cats=["Entertainment","Sports","News","Kids","Regional","Music"],
 langs=dict(Hindi=44,English=9,Tamil=8,Telugu=8,Kannada=6,Malayalam=4,Bengali=5,Marathi=6,Gujarati=5,Punjabi=2,Odia=2,Bhojpuri=1), lconf="Medium",
 lnote="Jio says 10+ languages without naming them. List and mix estimated from the national channel line-up.", src=["jiotv","jiotv_faq"],
 lines=[line("Connected TV",[13,6],["CTV","OTT"],["CTV/Smart TV"],["Video"],"CTV",["fibre","sportmix"],{"Cricket fans":47,"Drama and serial fans":44,"News followers":39,"Movie buffs":38,"Young parents":31},True,price_row=13,
   pnote="Two rows gave ₹155 (OTT) and ₹165 (CTV) for one TV app with the same 18M users. We use the CTV row because JioTV+ runs only on TVs.")],
 mau=("Low","As listed. Both rows show exactly 18,000,000, so one was probably copied from the other. Counted once."), note="Pre-installed on Jio set-top boxes, so it overlaps heavily with Jio Set-Top Box.", group="jiohome")
prop(id="jiostb", name="Jio Set-Top Box", owner="Jio Platforms", cats=["Entertainment","Sports","News","Kids","Regional"],
 langs=dict(Hindi=47,English=6,Tamil=8,Telugu=9,Kannada=5,Malayalam=3,Bengali=5,Marathi=6,Gujarati=6,Punjabi=3,Odia=1,Bhojpuri=1), lconf="Medium",
 lnote="Same Jio channel line-up as JioTV+, leaning slightly more to regional mass channels.", src=["jiotv"],
 lines=[line("Set-top box home screen and live TV",[16],["CTV"],["CTV/Smart TV"],["Video","Display"],"CTV",["fibre","stb"],{"Drama and serial fans":49,"News followers":43,"Cricket fans":42,"Young parents":33,"Movie buffs":33},True)],
 mau=("Medium","As listed. A device base, not an app, so it counts people in homes with the box."), note="Listed as “Jio Setup Box”. A different buy from JioTV+, but largely the same homes: do not add the two reaches.", group="jiohome")
prop(id="sunnxt", name="Sun NXT", owner="Sun TV Network", cats=["Entertainment","Regional","Music","Kids"],
 langs=dict(Tamil=48,Telugu=22,Kannada=14,Malayalam=11,Bengali=3,Marathi=2), lconf="High",
 lnote="Languages of the shows and films. Hindi and English are menu languages, so they are left out on purpose.", src=["sun"],
 lines=[line("App on mobile, web and TV",[7],["OTT","App"],MOB+["Web","CTV/Smart TV"],["Video","Display"],"OTT",["south","serials"],{"Regional cinema fans":61,"Drama and serial fans":52,"Movie buffs":48,"Music lovers":24,"Young parents":21},True)],
 mau=("Medium","As listed. In line with a service that has reported 20M+ users."), note="The strongest pure South India option. Will not show for a Hindi or English brief.")
prop(id="aajtak", name="Aaj Tak", owner="India Today Group", cats=["News"], langs=dict(Hindi=100), lconf="High", lnote="Hindi news brand.", src=["aajtak"],
 lines=[line("Live TV app",[3],["OTT","App"],MOB,["Video","Display"],"OTT",["hindinews"],{"News followers":82,"Cricket fans":33,"Auto intenders":15,"Investors and business":13},True),
        line("aajtak.in website",[30],["Web/mWeb"],["Web"],["Display","Video"],"WEB",["hindinews"],{"News followers":78,"Cricket fans":31,"Auto intenders":14,"Investors and business":12},False)],
 mau=("Medium","As listed. The site is by far the larger audience, which fits older Comscore data."), note="The app and the website are one news brand, so it appears once with two ways to buy it.")
prop(id="dramabox", name="DramaBox", owner="StoryMatrix", cats=["Entertainment"], langs=dict(Hindi=62,English=38), lconf="Medium", lnote="Dubbed and subtitled foreign shorts. Hindi share estimated from India usage.", src=["dramabox","ficci","kantar"],
 lines=[line("Mobile app",[2],["OTT","App"],MOB,["Video","Display"],"MICRO",["romance"],{"Drama and serial fans":71,"Beauty and fashion":19,"K-drama and Asian content":17,"Movie buffs":22},False)],
 mau=("Medium","As listed."), note="One to two minute vertical episodes. Counted as video, but not as premium video.", origin="Global app with Indian users")
prop(id="sodareels", name="Soda Reels", owner="Yu Qiaodan (developer)", cats=["Entertainment"], langs=dict(Hindi=60,English=32,Bengali=8), lconf="Medium", lnote="Store listing includes Hindi, English and Bengali. Mix estimated.", src=["soda","ficci"],
 lines=[line("Mobile app",[9],["OTT","App"],MOB,["Video","Display"],"MICRO",["action"],{"Drama and serial fans":66,"Movie buffs":26,"Music lovers":12},False)],
 mau=("Low","As listed. Very small app with no public figure to check against."), note="Vertical short drama, under 200K users. Useful only as a top-up.", origin="Global app with Indian users")
prop(id="fundrama", name="Fun Drama", owner="Not confirmed", cats=["Entertainment"], langs=dict(Hindi=55,English=45), lconf="Low", lnote="No public language list found. Assumed from similar short-drama apps.", src=["ficci"],
 lines=[line("Mobile app",[10],["OTT","App"],["Android"],["Video","Display"],"MICRO",["romance","lowend"],{"Drama and serial fans":68,"Beauty and fashion":15,"Movie buffs":19},False,"Low")],
 mau=("Low","As listed. The smallest property in the file."), note="50K users. Too small to plan alone.", origin="Global app with Indian users")
prop(id="viki", name="Rakuten Viki", owner="Rakuten (US/Japan)", cats=["Entertainment"], langs=dict(English=100), lconf="Medium", lnote="Korean, Chinese and Japanese shows watched with English subtitles. No Indian-language shows.", src=["viki"],
 lines=[line("App on mobile, web and TV",[5],["OTT","App"],MOB+["Web","CTV/Smart TV"],["Video","Display"],"OTT",["asian"],{"K-drama and Asian content":93,"Drama and serial fans":57,"Beauty and fashion":41,"Music lovers":33},True)],
 mau=("Low","As listed. Not confirmed by a public source."), note="US-based service with no Indian programming. Some Indians do pay for it, so it can be switched back on.", origin="Non-Indian", held=True)
prop(id="plex", name="Plex", owner="Plex Inc. (US)", cats=["Entertainment"], langs=dict(English=100), lconf="Medium", lnote="Free catalogue is Western films and channels in English.", src=["plex"],
 lines=[line("App on mobile, web and TV",[8],["OTT","App"],MOB+["Web","CTV/Smart TV"],["Video","Display"],"OTT",["selfhost"],{"Tech enthusiasts":64,"Movie buffs":58,"Smart-home households":34},True)],
 mau=("Low","As listed. Not confirmed by a public source."), note="US service used mainly for personal media libraries. No Indian channels found.", origin="Non-Indian", held=True)
prop(id="samsung", name="Samsung TV Plus", owner="Samsung", cats=["Entertainment","News","Music","Kids","Regional","Sports"],
 langs=dict(Hindi=40,English=22,Tamil=8,Telugu=8,Kannada=6,Malayalam=4,Bengali=4,Marathi=3,Punjabi=3,Gujarati=2), lconf="Medium", lnote="Samsung says 14 languages without listing them. We show the ten we are comfortable with.", src=["samsung"],
 lines=[line("Samsung smart TVs",[18],["CTV"],["CTV/Smart TV"],["Video","Display"],"CTV",["premiumtv"],{"Movie buffs":45,"News followers":41,"Auto intenders":34,"Smart-home households":38,"Young parents":30},True)],
 mau=("Medium","As listed. Samsung publishes growth for India but not a user count."), note="Best income profile on TV. The price is the highest in the file, so confirm it before planning.", origin="Global brand, Indian channels")
prop(id="xiaomi", name="Xiaomi TV+", owner="Xiaomi", cats=["Entertainment","News","Music","Regional","Sports"],
 langs=dict(Hindi=50,English=10,Tamil=8,Telugu=9,Kannada=6,Malayalam=4,Bengali=5,Marathi=4,Punjabi=2,Gujarati=2), lconf="Medium", lnote="Xiaomi's TV software promotes 15 languages. List and mix estimated.", src=["xiaomi","xiaomi_lang"],
 lines=[line("Xiaomi smart TVs",[17],["CTV"],["CTV/Smart TV"],["Video"],"CTV",["midtv"],{"Movie buffs":44,"News followers":40,"Cricket fans":36,"Smart-home households":23,"Tech enthusiasts":22},True)],
 mau=("Medium","As listed. The exact figure suggests it came from a platform report."), note="Free live channels on one of India's largest smart TV bases.", origin="Global brand, Indian channels")
prop(id="coolita", name="Coolita Channel", owner="Skyworth / Coolita", cats=["Entertainment"], langs=dict(Hindi=78,English=22), lconf="Low", lnote="Known Indian channels on it are Hindi. Other languages not confirmed.", src=["coolita"],
 lines=[line("Coolita smart TVs",[11],["CTV"],["CTV/Smart TV"],["Video"],"CTV",["valuetv"],{"Movie buffs":41,"Drama and serial fans":37,"Music lovers":21,"Cricket fans":27},True)],
 mau=("Low","As listed. No public figure to check against."), note="Runs on entry-price TVs such as Croma, Thomson and Itel, so it reaches value homes.", origin="Global brand, Indian channels")
prop(id="tclchannel", name="TCL Channel", owner="TCL / FFalcon", cats=["Entertainment","News"], langs=dict(Hindi=68,English=32), lconf="Low", lnote="Hindi channels confirmed. Other languages not confirmed.", src=["tcl"],
 lines=[line("TCL and iFFALCON smart TVs",[15],["CTV"],["CTV/Smart TV"],["Video"],"CTV",["bigtv"],{"Movie buffs":46,"News followers":33,"Tech enthusiasts":26,"Smart-home households":25,"Auto intenders":19},True)],
 mau=("Low","As listed. No public figure to check against."), note="Same owner as BrowseHere and MovieArk, so expect shared viewers.", origin="Global brand, Indian channels", group="tcl")
prop(id="browsehere", name="BrowseHere TV Browser", owner="TCL / FFalcon", cats=["Utilities"], langs=dict(Hindi=55,English=45), lconf="Low", lnote="A browser has no language of its own. This reflects what its users probably read.", src=["browsehere"],
 lines=[line("Browser app on smart TVs",[14],["CTV"],["CTV/Smart TV"],["Display"],"CTV",["browse"],{"Tech enthusiasts":39,"Movie buffs":36,"Cricket fans":34,"Smart-home households":24},False,"Low")],
 mau=("Low","As listed. No public figure to check against."), note="A web browser, not a channel. Treated as display only, so it stays out of video plans even though it costs as much as premium TV.", origin="Global brand, Indian channels", group="tcl")
prop(id="movieark", name="MovieArk", owner="TCL / FFalcon", cats=["Entertainment"], langs=dict(English=100), lconf="Low", lnote="No Indian-language titles confirmed, so only English is claimed.", src=["movieark"],
 lines=[line("App on Android and Google TVs",[20],["CTV"],["CTV/Smart TV"],["Video"],"CTV",["freefilm"],{"Movie buffs":74,"Drama and serial fans":25,"Smart-home households":17},True,"Low")],
 mau=("Low","Looks too high: 1.25M monthly users in India against about 2M Play installs worldwide. Ask for proof before buying."), note="Free older films. Reach is doubtful.", origin="Global app with Indian users", group="tcl")
def web(id,name,owner,row,cats,langs,traits,aff,lconf,lnote,mau,note,src=[],media=["Display","Video"],conf="Medium",boost={}):
    prop(id=id,name=name,owner=owner,cats=cats,langs=langs,lconf=lconf,lnote=lnote,src=src,mau=mau,note=note,boost=boost,
         lines=[line("Website",[row],["Web/mWeb"],["Web"],media,"WEB",traits,aff,False,conf)])
web("moneycontrol","Moneycontrol","Network18",21,["Finance","News"],dict(English=86,Hindi=14),["finance"],{"Investors and business":84,"News followers":62,"Auto intenders":31,"Tech enthusiasts":29},"Medium","English site with a Hindi edition. Mix estimated.",
 ("High","Verified: equals Comscore's 44.86M for March 2026."),"The most affluent site in the file, and one of the most male.",["mc"])
web("newsbytes","NewsBytes","NewsBytes",22,["News","Lifestyle"],dict(English=62,Hindi=38),["snack"],{"Tech enthusiasts":43,"News followers":55,"Auto intenders":28,"Movie buffs":31},"High","Publishes in English and Hindi. Mix estimated.",
 ("Low","Doubtful. The company has claimed about 17M, but a traffic tool showed about 1.15M visits a month in 2025. Ask for analytics."),"Short-read news for younger readers. Check reach first.",["newsbytes","newsbytes_sr","newsbytes_lang"],["Display"])
web("cricbuzz","Cricbuzz","Times Internet",23,["Sports"],dict(English=72,Hindi=14,Tamil=4,Telugu=4,Kannada=3,Marathi=2,Bengali=1),["cricket"],{"Cricket fans":97,"News followers":28,"Auto intenders":27,"Tech enthusiasts":24},"High","Seven languages are published. Mix estimated, since the main site is English.",
 ("Medium","As listed. Swings widely with the cricket calendar."),"Pure cricket. Reach falls sharply outside big series.",["cricbuzz"])
web("nbt","Navbharat Times","Times Internet",24,["News","Lifestyle"],dict(Hindi=100),["hindinews","lifestyle"],{"News followers":74,"Movie buffs":29,"Cricket fans":30,"Beauty and fashion":17},"High","Hindi daily.",("Medium","As listed. Round figure, so probably an estimate."),"Hindi news with a bigger lifestyle section than its rivals.",boost={"Delhi NCR":1.6,"Mumbai":1.3})
web("learncbse","LearnCBSE","LearnCBSE",25,["Education"],dict(English=88,Hindi=12),["exam"],{"Students and exam prep":91,"Young parents":27,"Tech enthusiasts":14},"Medium","CBSE study notes, mostly in English.",("Low","As listed. Peaks before board exams, so a flat monthly figure is weak."),"Many users are under 18. Shares cover adults only, and child-safety ad rules apply.",media=["Display"],boost={"Delhi NCR":1.5,"Haryana":1.4})
web("hindustantimes","Hindustan Times","HT Media",26,["News","Lifestyle","Entertainment"],dict(English=100),["ennews","lifestyle"],{"News followers":79,"Movie buffs":34,"Auto intenders":26,"Beauty and fashion":24,"Investors and business":25},"High","English daily.",("Medium","As listed. Round figure, so probably an estimate."),"The best English news option for women in metros.",boost={"Delhi NCR":1.5,"Mumbai":1.1})
web("livehindustan","Live Hindustan","HT Media",27,["News","Regional"],dict(Hindi=100),["hindinews","hyper"],{"News followers":80,"Students and exam prep":26,"Cricket fans":29},"High","Hindi daily (Hindustan).",("Medium","As listed. Round figure, so probably an estimate."),"Core strength is UP, Bihar, Jharkhand and Uttarakhand.",boost={"Uttar Pradesh":2.6,"Bihar":2.8,"Jharkhand":2.6,"Uttarakhand, HP and J&K":2.6,"Rajasthan":.35,"Madhya Pradesh":.4,"Maharashtra":.3,"Gujarat":.3,"Mumbai":.5})
web("jagran","Dainik Jagran","Jagran Prakashan",28,["News","Regional"],dict(Hindi=100),["hindinews","print"],{"News followers":81,"Auto intenders":13,"Cricket fans":27,"Young parents":15},"High","Hindi daily.",("Medium","As listed. Round figure, so probably an estimate."),"Older, North India audience. Weak for young adults.",boost={"Uttar Pradesh":1.7,"Bihar":1.3,"Haryana":1.3,"Punjab":1.2,"Maharashtra":.5,"Gujarat":.5,"Mumbai":.6})
web("eenadu","Eenadu","Ushodaya / Ramoji Group",29,["News","Regional"],dict(Telugu=100),["print"],{"News followers":80,"Regional cinema fans":33,"Cricket fans":28,"Students and exam prep":16},"High","Telugu daily.",("Medium","As listed. Round figure, so probably an estimate."),"The Telugu choice. Nearly all users are in Telangana and Andhra Pradesh.",boost={"Karnataka":.3,"Bengaluru":.5})

# ---------- build ----------
raw=list(csv.DictReader(open(ROOT/"data/input.csv",encoding="utf-8")))
for i,r in enumerate(raw,1): r.update(n=i,cpm=int(r["cpm_inr"]),mau=int(r["monthly_users"].replace(",","")))
R={r["n"]:r for r in raw}
med={t:statistics.median(r["cpm"] for r in raw if r["type"]==t) for t in ("OTT","CTV","Web")}
FACTOR={"OTT":.70,"CTV":.75,"Web":.60}

def price(t,cpm,mau):
    m=med[t]; flag = cpm>=1.5*m or cpm<=.6*m
    bench=min(cpm,1.25*m) if flag else cpm
    f=FACTOR[t]; why=f"{f:.0%} of price for {t}"
    if mau>=100e6: f+=.10; why+=", +10 points for 100M+ users"
    elif mau<1e6: f-=.10; why+=", −10 points for under 1M users"
    floor=int(bench*f//5*5)
    txt=f"{why}. ₹{bench:g} × {f:.0%}, rounded down to the nearest ₹5."
    if flag: txt=f"Listed price is {cpm/m:.1f}× the {t} median, so the floor starts from a capped ₹{bench:g}. "+txt
    return dict(cpm=cpm,floor=floor,flag=flag,ratio=round(cpm/m,2),median=m,bench=round(bench),floor_method=txt)

def profile(l,p):
    b=BASE[l["base"]]; nm=BASE_NAME[l["base"]]
    male=b["male"]; steps=[b["g"]]; age=b["age"][:]; inc=b["inc"][:]; metro=b["metro"]; names=[]
    for t in l["traits"]:
        lab,dm,a,i,me=T[t]; names.append(lab); male+=dm; metro+=me
        if dm: steps.append(f"{'+' if dm>0 else '−'}{abs(dm)} for {lab}")
        age=[x*y for x,y in zip(age,a)]; inc=[x*y for x,y in zip(inc,i)]
    gsrc=[b["gs"]] if b["gs"] else []
    if l.get("anchor"):
        v,s,txt=l["anchor"]; male=(male+v)/2; steps.append(f"averaged with {txt}"); gsrc.append(s)
    male=max(8,min(92,male)); u=b["unk"]; m=round(male*(100-u)/100); metro=max(10,min(60,metro))
    gm="; then ".join(steps)+f". That gives {male:.0f}% male among known users. {u}% is set aside as unknown."
    adj=", ".join(names)
    return dict(gender=[m,100-u-m,u],age=lr(age),income=lr(inc),metro=metro,gsrc=gsrc,
      m_gender=gm, m_age=f"Starts from the {nm}, then shifted for {adj}. Rescaled to 100%.",
      m_income=f"Starts from the {nm}, then shifted for {adj}. Rescaled to 100%.",
      m_metro=f"Starts from {b['metro']}% for the {nm}, adjusted for {adj}. Split across the eight cities by city size and language.")

out=[]
for p in P:
    boost=p.get("boost",{}); assert sum(p["langs"].values())==100,p["id"]
    lines=[]
    for l in p["lines"]:
        pr=profile(l,p); src_row=R[l.get("price_row",l["rows"][0])]; mau=src_row["mau"]
        a=spread(METRO,p["langs"],boost); s=spread(STATE,p["langs"],boost)
        geo={k:round(v*pr["metro"]/100,5) for k,v in a.items()}; geo.update({k:round(v*(1-pr["metro"]/100),5) for k,v in s.items()})
        lines.append(dict(label=l["label"],rows=[n+1 for n in l["rows"]],type=src_row["type"],env=l["env"],platforms=l["plat"],media=l["media"],premium=l["premium"],mau=mau,
            **price(src_row["type"],src_row["cpm"],mau),**pr,geo=geo,affinity=l["aff"],conf=l["conf"],price_note=l.get("pnote","")))
    lead=max(lines,key=lambda x:x["mau"]); st={}
    for k,v in lead["geo"].items(): k=METRO_STATE.get(k,k); st[k]=st.get(k,0)+v
    top=sorted(st.items(),key=lambda x:-x[1]); national=sum(v for _,v in top[:5])<.75
    core=[k for k,v in top if v>=.05]
    out.append(dict(id=p["id"],name=p["name"],owner=p["owner"],origin=p.get("origin","Indian"),held=p.get("held",False),group=p.get("group",p["id"]),
        listed=sorted({R[n]["property_name"] for l in p["lines"] for n in l["rows"]}),rows=sorted(n+1 for l in p["lines"] for n in l["rows"]),
        categories=p["cats"],languages=p["langs"],lang_conf=p["lconf"],lang_note=p["lnote"],national=national,states=core,
        geo_note=("National: no five states hold three quarters of its users." if national else "Named states: five or fewer states hold at least three quarters of its users.")+" State shares come from its language mix and each state's online population.",
        mau=lead["mau"],mau_conf=p["mau"][0],mau_note=p["mau"][1],note=p["note"],sources=p["src"],lines=lines))

issues=[
 ("Duplicate","JioHotstar","Rows 1 and 12","Same service listed for mobile and for TV.","Merged into one property with two buying options (₹155 and ₹220). Reach uses the larger audience, never the sum."),
 ("Duplicate","ZEE5","Rows 4 and 19","Same service listed for mobile and for TV.","Merged into one property with two buying options (₹180 and ₹235)."),
 ("Name variant","JioTV+","Rows 6 and 13","“JioTV+: LiveTV & OTTs” and “Jiotv+” are one TV app, with identical 18M users and two prices.","Merged. Kept the TV price of ₹165, because the app runs only on TVs."),
 ("Name variant","Aaj Tak","Rows 3 and 30","“Hindi News:Aaj Tak Live TV App” and aajtak.in are one news brand.","Merged into one property with an app option (₹110) and a website option (₹70)."),
 ("Name clean-up","Jio Set-Top Box","Row 16","Listed as “Jio Setup Box”.","Renamed. Kept apart from JioTV+ because it is a device, but marked as the same homes."),
 ("Price outlier","Plex","Row 8","₹265 is 1.7× the OTT median of ₹155.","Flagged. Floor starts from a capped ₹194. Also held back as non-Indian."),
 ("Price outlier","Sun NXT","Row 7","₹245 is 1.6× the OTT median.","Flagged. Floor starts from a capped ₹194. May be a genuine regional premium."),
 ("Price outlier","Samsung TV Plus","Row 18","₹330 is 1.5× the CTV median of ₹220.","Flagged. Floor starts from a capped ₹275. May reflect wealthier homes: confirm the quote."),
 ("Non-Indian","Rakuten Viki","Row 5","US-based service for Korean and Asian drama, with no Indian programming.","Held back from results. One switch brings it back."),
 ("Non-Indian","Plex","Row 8","US service for personal media and Western channels.","Held back from results. One switch brings it back."),
 ("Doubtful users","MovieArk","Row 20","1.25M monthly users in India against about 2M Play installs worldwide.","Kept as listed with low confidence and a warning."),
 ("Doubtful users","NewsBytes","Row 22","15M users listed, but a traffic tool showed about 1.15M visits a month in 2025.","Kept as listed with low confidence and a warning."),
 ("Wrong format","BrowseHere TV Browser","Row 14","A web browser priced like premium TV video.","Set to display only and Utilities, so it stays out of video plans."),
 ("Wrong format","Short-drama apps","Rows 2, 9 and 10","DramaBox, Soda Reels and Fun Drama are listed as OTT but are vertical mobile clips.","Still video, but not counted as premium video."),
 ("Shared audience","TCL Channel, BrowseHere, MovieArk","Rows 14, 15 and 20","All three belong to TCL's FFalcon.","Combined reach counts the group once."),
 ("Verified","Moneycontrol","Row 21","44,860,000 matches Comscore's March 2026 figure.","Marked as known, high confidence."),
]
# Published row numbers match a spreadsheet, where the header is row 1. Inside this script, 1 is the first data row.
issues=[(k,w,re.sub(r"\d+",lambda m:str(int(m[0])+1),r),f,d) for k,w,r,f,d in issues]
data=dict(generated="17 Dec 2026",input_rows=len(raw),languages=LANGS,metros=METROS,states=list(STATE),metro_state=METRO_STATE,weights={**{k:v[0] for k,v in METRO.items()},**{k:v[0] for k,v in STATE.items()}},medians=med,universe=664900000,sources=SRC,properties=out,
  issues=[dict(zip(("kind","who","rows","found","did"),i)) for i in issues])
(ROOT/"data/inventory.json").write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding="utf-8")
with open(ROOT/"data/inventory_clean.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow("property,buying_option,input_rows,environment,platform,media_type,premium_video,category,languages,geography,cpm_inr,price_flag,floor_cpm_inr,monthly_users,users_confidence,male,female,unknown,age_18_24,age_25_34,age_35_44,age_45_54,age_55_plus,hhi_premium,hhi_upper_middle,hhi_middle,hhi_lower_middle,hhi_value,top8_metro_share,held_back".split(","))
    for p in out:
        for l in p["lines"]:
            w.writerow([p["name"],l["label"],"|".join(map(str,l["rows"])),"|".join(l["env"]),"|".join(l["platforms"]),"|".join(l["media"]),l["premium"],"|".join(p["categories"]),"|".join(p["languages"]),"National" if p["national"] else "|".join(p["states"]),l["cpm"],l["flag"],l["floor"],l["mau"],p["mau_conf"],*l["gender"],*l["age"],*l["income"],l["metro"],p["held"]])
tpl=(ROOT/"src/template.html").read_text(encoding="utf-8") if (ROOT/"src/template.html").exists() else None
if tpl: (ROOT/"index.html").write_text(tpl.replace("/*DATA*/null",json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("</","<\\/")),encoding="utf-8")
print(f"{len(raw)} rows -> {len(out)} properties, {sum(p['held'] for p in out)} held back")
if __name__=="__main__":
    for p in out:
        for l in p["lines"]: print(f"{p['name'][:20]:20} {l['type']:4}{l['cpm']:4}/{l['floor']:<4}{'!' if l['flag'] else ' '} g{l['gender']} a{l['age']} i{l['income']} m{l['metro']} {'Nat' if p['national'] else ','.join(p['states'])}")
