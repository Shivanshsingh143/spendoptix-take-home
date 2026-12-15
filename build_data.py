"""Turns data/raw.csv (30 rows) into data/properties.json and data/properties_clean.csv.
Every rule lives here, so any number in the app can be traced and changed in one place."""
import csv, json, math, statistics as st
raw=list(csv.DictReader(open('data/raw.csv',encoding='utf-8')))
for i,r in enumerate(raw): r['row']=i+2; r['cpm_inr']=int(r['cpm_inr']); r['monthly_users']=int(r['monthly_users'])
MED={t:st.median([r['cpm_inr'] for r in raw if r['type']==t]) for t in ('OTT','CTV','Web')}
SRC={
'iamai':('IAMAI-Kantar, Internet in India 2024','https://www.iamai.in/sites/default/files/research/Kantar_%20IAMAI%20report_2024_.pdf'),
'comscore':('exchange4media: Comscore OTT gender data, Dec 2025','https://www.exchange4media.com/digital-news/indias-streaming-boom-has-a-gender-disparity-far-fewer-women-than-men-watching-ott-152667.html'),
'jh':('exchange4media: JioHotstar 440M monthly users','https://www.exchange4media.com/media-tv-news/jiostar-reports-10-revenue-growth-in-q2-jiohotstar-reaches-440-million-monthly-users-159688.html'),
'jhl':('JioStar release: 19 languages','https://cdn.jiostar.com/jiostar/wp-content/uploads/2026/01/JioHotstar-Introduces-Monthly-Plans.pdf'),
'zee':('Zee annual report 2025: ZEE5 in 12 languages','https://www.zee.com/investor-relations/annual-report-2025/pdf/digital.pdf'),
'zeed':('Sci-Tech Today: ZEE5 audience statistics','https://www.sci-tech-today.com/stats/zee5-statistics/'),
'jio':('Jio: JioTV+ device support','https://www.jio.com/help/faq/jiofiber/set-top-box/ott-apps/can-i-use-jiotv-on-other-devices-also'),
'jiol':('ThePrint: JioTV+, 800+ channels in 10+ languages','https://theprint.in/tech/reliance-jio-launches-jiotv-app-with-access-to-800-digital-tv-channels-brings-2-in-1-offer/2230945'),
'sun':('App Store: Sun NXT for Apple TV','https://apps.apple.com/app/id1219675433'),
'sam':('Samsung: TV Plus India, 14 languages','https://news.samsung.com/in/from-kapil-sharma-to-khatra-khatra-khatra-samsung-tv-plus-brings-kings-of-comedy-to-free-streaming'),
'cool':('MediaNews4U: Coolita on 5M Indian TVs','https://www.medianews4u.com/?p=2514748'),
'cric':('The Media Ant: Cricbuzz audience (SimilarWeb)','https://www.themediaant.com/blog/?p=23351'),
'cricv':('Semrush: Cricbuzz visits in India','https://www.semrush.com/website/top/india/sports/'),
'mc':('Indian Television: Moneycontrol 63.38M visitors','https://indiantelevision.com/?p=216477'),
'micro':('exchange4media: Kantar microdrama profile','https://www.exchange4media.com/digital-news/microdrama-reaches-76-mn-indians-new-media-touchpoint-kantar-160846.html'),
'micro2':('MediaNews4U: FICCI-EY microdrama users','https://www.medianews4u.com/?p=2496754'),
'viki':('The Daily Guardian: Viki subtitles in India','https://thedailyguardian.com/glamorama/k-pop/best-apps-to-watch-k-dramas-in-english-and-hindi-top-platforms-for-2025-fans-652050/'),
'ormax':('Ormax OTT Audience Report 2026','https://www.ormaxmedia.com/stories/the-ormax-ott-audience-report-2026.html')}
LANGS=['Hindi','English','Tamil','Telugu','Kannada','Malayalam','Bengali','Marathi','Gujarati','Punjabi','Odia','Assamese','Bhojpuri']
METROS=['Mumbai','Delhi NCR','Bengaluru','Hyderabad','Chennai','Pune','Kolkata','Ahmedabad']
MW=dict(zip(METROS,[20,24,13,10,10,7,12,7]))
M2S=dict(zip(METROS,['Maharashtra','Delhi','Karnataka','Telangana','Tamil Nadu','Maharashtra','West Bengal','Gujarat']))
# rest-of-state weight (outside the 8 metros) and main language
ST={'Uttar Pradesh':(15,'Hindi'),'Maharashtra':(9,'Marathi'),'Bihar':(8,'Hindi'),'West Bengal':(6,'Bengali'),'Madhya Pradesh':(6.5,'Hindi'),'Rajasthan':(6.5,'Hindi'),'Karnataka':(5,'Kannada'),'Tamil Nadu':(6.5,'Tamil'),'Andhra Pradesh':(5,'Telugu'),'Telangana':(2.5,'Telugu'),'Gujarat':(5.5,'Gujarati'),'Kerala':(4,'Malayalam'),'Delhi':(.2,'Hindi'),'Punjab':(3.2,'Punjabi'),'Haryana':(2.6,'Hindi'),'Odisha':(3.3,'Odia'),'Jharkhand':(2.7,'Hindi'),'Assam':(2.4,'Assamese'),'Uttarakhand':(1.1,'Hindi'),'Other states':(5,'Hindi')}
HINDI_OK={'Maharashtra','Gujarat','Punjab','Delhi'}
# Baselines. women% / ages 18-24..55+ / income Premium..Value
BASE={'OTT':dict(f=36,a=[30,32,20,11,7],i=[6,12,26,32,24],m=1.3,u=5),
      'CTV':dict(f=44,a=[20,30,25,15,10],i=[16,24,31,20,9],m=2.2,u=10),
      'Web':dict(f=35,a=[22,30,23,14,11],i=[8,15,28,29,20],m=1.3,u=12)}
O=[1]*5
SIG={ # label, women pts, age multipliers, income multipliers, metro multiplier
'sports':('live cricket and sport',-6,[1.1,1.15,1,.9,.7],[1,1.1,1.05,1,.9],1.05),
'serials':('TV serials and family drama',6,[.85,.95,1.15,1.2,1.15],[.9,.95,1.05,1.05,1],.95),
'movies':('film-led catalogue',0,[1.05,1.05,1,.9,.8],O,1),
'kdrama':('Korean and Asian drama',24,[1.35,1.15,.75,.5,.35],[1.3,1.25,1.05,.85,.7],1.3),
'micro':('short vertical dramas',12,[1.05,.92,1.1,.95,.75],[.5,.7,1,1.2,1.3],.75),
'news':('news',-3,[.7,.9,1.1,1.3,1.5],O,1),
'finance':('markets and personal finance',-9,[.7,1.25,1.25,1,.9],[2.2,1.6,1,.6,.4],1.35),
'education':('school study material',11,[3.2,.6,.9,.5,.3],[.8,.95,1.1,1.1,1],.9),
'english':('English-first content',0,[1.1,1.05,1,.9,.85],[1.7,1.4,1.1,.75,.55],1.4),
'hindi':('Hindi-only content',0,[.95,.95,1,1.05,1.1],[.6,.75,1,1.15,1.2],.8),
'south':('South Indian language content',4,[.95,1,1.05,1.05,1],[1,1.05,1.05,1,.9],1.05),
'livetv':('live TV watched by the whole home',2,[.8,.9,1.1,1.2,1.3],O,1),
'premiumtv':('higher-priced TV sets',0,[.85,1.05,1.15,1.05,.9],[1.7,1.4,1,.6,.35],1.25),
'midtv':('mid-priced TV sets',0,O,[.8,1,1.15,1.05,.9],.95),
'valuetv':('budget TV sets',0,[1.1,1.05,1,.9,.95],[.5,.75,1.15,1.25,1.1],.8),
'broadband':('homes with paid broadband',0,O,[1.1,1.2,1.1,.85,.6],1.1),
'utility':('a tool, not a content service',-5,[1.1,1.1,1,.85,.7],O,1),
'short':('short, quick-read stories',3,[1.35,1.2,.9,.6,.5],O,1.05),
'tech':('hobbyist media-server users',-11,[1.1,1.35,1.05,.7,.5],[1.4,1.3,1,.8,.6],1.2),
'careers':('jobs and exam results coverage',2,[1.35,1.1,.9,.8,.7],[.8,.9,1.05,1.1,1],.95),
'smalltown':('small-town readership',-1,[.9,.95,1.05,1.1,1.15],[.8,.9,1,1.1,1.15],.75),
'cityhindi':('Delhi and Mumbai city coverage',3,[1.05,1.05,1,.95,.9],[1.3,1.2,1.05,.95,.85],1.35),
'tvnews':('TV news brand',-2,[.95,1,1.05,1.05,1],O,1.05),
'lifestyle':('lifestyle and entertainment coverage',4,[1.1,1.1,1,.9,.8],[1.05,1.05,1,1,1],1)}
A11=LANGS[:11]
JL=['Hindi','English','Tamil','Telugu','Kannada','Malayalam','Bengali','Marathi'],['Gujarati','Punjabi','Odia','Bhojpuri']
TV=['CTV/Smart TV']; MOB=['Android','iOS']
S5=['Tamil Nadu','Andhra Pradesh','Telangana','Karnataka','Kerala']
# name, raw names+types, env/platform/media per line, categories, main langs, side langs, signals, affinities, extras
def ln(src,typ,env,plat,media): return dict(src=src,type=typ,env=env,plat=plat,media=media)
V=['Video']; D=['Display']; DV=['Display','Video']
P=[
dict(id='jiohotstar',n='JioHotstar',L=[ln('JioHotstar','OTT',['OTT'],MOB+['Web'],DV),ln('JioHotstar','CTV',['CTV'],TV,V)],c=['Entertainment','Sports','Kids','Regional'],l=JL,s=['sports','serials'],af=['Cricket fans','Movie buffs','TV serial fans','Young parents','Auto intenders'],prem=1,lang=('Known','High','JioStar lists 19 languages. The 12 in the fixed list are shown.','jhl'),women=(35.2,1,'Comscore, December 2025, reports 64.8% men and 35.2% women','comscore'),check=('JioStar reported about 440M monthly users for Jul-Sep 2026. The CSV figure is lower but the same order of size, so it is kept as the careful number.','jh')),
dict(id='zee5',n='ZEE5',L=[ln('ZEE5: Movies, TV Shows, Series','OTT',['OTT'],MOB+['Web'],DV),ln('ZEE5: Movies, TV Shows, Series','CTV',['CTV'],TV,V)],c=['Entertainment','Regional','Kids'],l=(['Hindi','Tamil','Telugu','Kannada','Malayalam','Bengali','Marathi'],['English','Gujarati','Punjabi','Odia','Bhojpuri']),s=['serials','movies'],af=['TV serial fans','Movie buffs','Homemakers and family shoppers'],prem=1,lang=('Known','Medium','Zee reports 12 languages. The list is matched to the fixed list.','zee'),women=(33.6,.5,'A third-party site reports 33.6% women. It is a weak source, so it counts for half','zeed'),a25=(36.1,.5,'zeed'),check=('Press figures for ZEE5 range from about 100M to 150M users and do not agree, so the CSV figure is kept.','zeed')),
dict(id='jiotvplus',n='JioTV+',L=[ln('JioTV+: LiveTV & OTTs','OTT',['OTT'],TV,V),ln('Jiotv+','CTV',['CTV'],TV,V)],c=['Entertainment','News','Sports','Kids','Regional'],l=(JL[0],JL[1]+['Assamese']),s=['broadband','livetv','serials','sports'],af=['TV serial fans','Cricket fans','News followers','Young parents'],prem=1,grp='jio',lang=('Known','Medium','Launch coverage says 800+ channels in 10+ languages. The exact list here is an estimate.','jiol'),plat=('Known','High','Jio supports this app on its set-top box, Android TV, Apple TV and Fire TV. It is a TV app, so phones are not listed.','jio'),check=('Both CSV rows say exactly 18M, which confirms they are one audience listed twice.','jio')),
dict(id='jiostb',n='Jio Set-Top Box',L=[ln('Jio Setup Box','CTV',['CTV'],TV,DV)],c=['Entertainment','Regional','Utilities'],l=(JL[0],JL[1]),s=['broadband','livetv'],af=['TV serial fans','Cricket fans','Broadband homes'],grp='jio',flag=[('overlap','Overlaps JioTV+','JioTV+ comes preinstalled on this box, so most of these homes are already in JioTV+. Combined reach counts only the larger of the two.')]),
dict(id='sunnxt',n='Sun NXT',L=[ln('Sun NXT - Live TV & Movies','OTT',['OTT'],MOB+['Web','CTV/Smart TV'],V)],c=['Entertainment','Regional','Music','Kids'],l=(['Tamil','Telugu','Kannada','Malayalam'],['Bengali','Marathi','Hindi']),s=['south','serials','movies'],af=['South cinema fans','TV serial fans','Movie buffs'],prem=1,states=S5,lang=('Known','High','The Apple TV listing names Tamil, Telugu, Kannada, Malayalam, Hindi, Marathi and Bengali. Hindi is a side language.','sun'),plat=('Known','High','App Store listings cover phone and Apple TV; the service also has a website.','sun')),
dict(id='viki',n='Rakuten Viki',L=[ln('Viki: Asian Dramas & Movies','OTT',['OTT'],MOB+['Web','CTV/Smart TV'],V)],c=['Entertainment'],l=(['English'],['Hindi']),s=['kdrama','english'],af=['K-drama fans','Movie buffs','Beauty and fashion'],prem=1,glob='A global Asian-drama service. It serves Indian users, but the content is not Indian.',lang=('Known','Medium','Almost everything has English subtitles. Hindi subtitles cover some popular titles, so Hindi is a side language.','viki')),
dict(id='plex',n='Plex',L=[ln('Plex: Find Movies & TV Shows','OTT',['OTT'],MOB+['Web','CTV/Smart TV'],V)],c=['Entertainment'],l=(['English'],[]),s=['tech','movies','english'],af=['Tech enthusiasts','Movie buffs'],prem=1,glob='A global media app with a very small Indian base and mostly foreign content.'),
dict(id='dramabox',n='DramaBox',L=[ln('DramaBox - Stream Drama Shorts','OTT',['OTT','App'],MOB,V)],c=['Entertainment'],l=(['English'],['Hindi']),s=['micro'],af=['Short drama fans','TV serial fans'],glob='A global short-drama app. Titles are largely foreign and dubbed or subtitled.'),
dict(id='sodareels',n='Soda Reels',L=[ln('Soda Reels - Drama & show','OTT',['OTT','App'],MOB,V)],c=['Entertainment'],l=(['English'],['Hindi']),s=['micro'],af=['Short drama fans'],glob='A global short-drama app with a very small Indian base.'),
dict(id='fundrama',n='Fun Drama',L=[ln('Fun Drama - Watch Short Dramas','OTT',['OTT','App'],MOB,V)],c=['Entertainment'],l=(['English'],['Hindi']),s=['micro'],af=['Short drama fans'],glob='A global short-drama app with a very small Indian base.'),
dict(id='samsungtvplus',n='Samsung TV Plus',L=[ln('SAMSUNG TV PLUS','CTV',['CTV'],TV,V)],c=['Entertainment','News','Music','Kids','Regional','Sports'],l=(['Hindi','English','Tamil','Telugu'],['Kannada','Malayalam','Bengali','Marathi','Gujarati','Punjabi','Odia']),s=['premiumtv','livetv'],af=['Premium device owners','Movie buffs','News followers','Auto intenders'],prem=1,lang=('Known','Medium','Samsung reports channels in 14 languages. The exact list here is an estimate.','sam')),
dict(id='xiaomitvplus',n='Xiaomi TV+',L=[ln('Xiaomi TV+: Watch Live TV','CTV',['CTV'],TV,V)],c=['Entertainment','News','Music','Regional'],l=(['Hindi','English'],['Tamil','Telugu','Kannada','Malayalam','Bengali','Marathi','Punjabi']),s=['midtv','livetv'],af=['Movie buffs','News followers','Value-smart buyers'],prem=1),
dict(id='tclchannel',n='TCL Channel',L=[ln('TCL CHANNEL','CTV',['CTV'],TV,V)],c=['Entertainment','Music'],l=(['English','Hindi'],[]),s=['midtv','movies','english'],af=['Movie buffs','Value-smart buyers'],prem=1,glob='A global channel service built into TCL sets. Indian content share is not confirmed.'),
dict(id='coolita',n='Coolita Channel',L=[ln('Coolita Channel','CTV',['CTV'],TV,V)],c=['Entertainment','Music','News','Kids'],l=(['Hindi'],['English']),s=['valuetv','livetv'],af=['Value-smart buyers','TV serial fans'],prem=1,check=('Coolita reports over 5M active TVs in India, so 2M monthly users of its channel service is believable.','cool')),
dict(id='movieark',n='MovieArk',L=[ln('MovieArk: Stream Movies & Live','CTV',['CTV'],TV,V)],c=['Entertainment'],l=(['English'],['Hindi']),s=['movies','english','midtv','utility'],af=['Movie buffs'],glob='A free global movie app. It was not possible to confirm its Indian catalogue.'),
dict(id='browsehere',n='BrowseHere TV Browser',L=[ln('Browser TV Web - BrowseHere','CTV',['CTV'],TV,D)],c=['Utilities'],l=(['English','Hindi'],[]),s=['utility','midtv'],af=['Tech enthusiasts','Value-smart buyers'],glob='A web browser for TVs, used worldwide. It has no content of its own, so it is display only.'),
dict(id='aajtak',n='Aaj Tak',L=[ln('aajtak.in','Web',['Web/mWeb'],['Web'],DV),ln('Hindi News:Aaj Tak Live TV App','OTT',['App','OTT'],MOB,DV)],c=['News','Entertainment','Sports'],l=(['Hindi'],[]),s=['news','hindi','tvnews'],af=['News followers','Cricket fans','Auto intenders']),
dict(id='moneycontrol',n='Moneycontrol',L=[ln('moneycontrol.com','Web',['Web/mWeb'],['Web'],DV)],c=['Finance','News'],l=(['English'],['Hindi','Gujarati']),s=['finance','news','english'],af=['Investors and traders','Auto intenders','Business decision makers','News followers'],check=('Comscore data in the press showed 63.38M visitors in an earlier month. The CSV figure is the same order of size, so it is kept.','mc')),
dict(id='cricbuzz',n='Cricbuzz',L=[ln('cricbuzz.com','Web',['Web/mWeb'],['Web'],DV)],c=['Sports','News'],l=(['English'],['Hindi']),s=['sports','english'],af=['Cricket fans','Gamers','Auto intenders'],women=(31.4,1,'SimilarWeb, quoted by The Media Ant, shows 31.4% women','cric'),ages=([33,35],'cric'),check=('Semrush estimated 192M visits from India in October 2025. That is about 3 visits per user at 60M users, which is believable.','cricv')),
dict(id='hindustantimes',n='Hindustan Times',L=[ln('hindustantimes.com','Web',['Web/mWeb'],['Web'],DV)],c=['News','Entertainment','Lifestyle','Sports'],l=(['English'],[]),s=['news','english','lifestyle'],af=['News followers','Business decision makers','Beauty and fashion','Movie buffs']),
dict(id='newsbytes',n='NewsBytes',L=[ln('newsbytesapp.com','Web',['Web/mWeb'],['Web'],D)],c=['News','Lifestyle','Entertainment'],l=(['English'],['Hindi']),s=['short','news','english'],af=['News followers','Tech enthusiasts','Auto intenders']),
dict(id='navbharattimes',n='Navbharat Times',L=[ln('navbharattimes.indiatimes.com','Web',['Web/mWeb'],['Web'],DV)],c=['News','Entertainment','Lifestyle'],l=(['Hindi'],[]),s=['news','hindi','cityhindi','lifestyle'],af=['News followers','Homemakers and family shoppers','Movie buffs']),
dict(id='livehindustan',n='Live Hindustan',L=[ln('livehindustan.com','Web',['Web/mWeb'],['Web'],DV)],c=['News','Education','Regional'],l=(['Hindi'],[]),s=['news','hindi','careers'],af=['News followers','Students and exam takers'],states=['Uttar Pradesh','Bihar','Jharkhand','Uttarakhand','Delhi']),
dict(id='jagran',n='Jagran',L=[ln('jagran.com','Web',['Web/mWeb'],['Web'],DV)],c=['News','Regional','Lifestyle'],l=(['Hindi'],[]),s=['news','hindi','smalltown'],af=['News followers','Auto intenders','Homemakers and family shoppers'],states=['Uttar Pradesh','Bihar','Jharkhand','Uttarakhand','Delhi','Haryana','Punjab','Madhya Pradesh']),
dict(id='eenadu',n='Eenadu',L=[ln('eenadu.net','Web',['Web/mWeb'],['Web'],D)],c=['News','Regional'],l=(['Telugu'],[]),s=['news','south'],af=['News followers','South cinema fans'],states=['Andhra Pradesh','Telangana']),
dict(id='learncbse',n='LearnCBSE',L=[ln('learncbse.in','Web',['Web/mWeb'],['Web'],D)],c=['Education'],l=(['English'],['Hindi']),s=['education'],af=['Students and exam takers','Young parents'],flag=[('minors','Many users are likely under 18','This is a school study site. The age split covers adults only, so adult reach here is probably overstated. Check age rules before buying.')]),
]
def rnd(v):
    t=sum(v); v=[x*100/t for x in v]; f=[math.floor(x) for x in v]
    for i in sorted(range(len(v)),key=lambda i:f[i]-v[i])[:100-sum(f)]: f[i]+=1
    return f
def fl5(x): return int(x//5*5)
out=[];used=set()
for p in P:
    lines=[]
    for L in p['L']:
        r=next(r for r in raw if r['property_name']==L['src'] and r['type']==L['type']); used.add(r['row'])
        ratio=r['cpm_inr']/MED[L['type']]; outl=ratio>=1.5 or ratio<=.5
        k=.70 if outl else {'OTT':.75,'CTV':.80,'Web':.65}[L['type']]
        lines.append(dict(src=r['property_name'],row=r['row'],type=L['type'],env=L['env'],plat=L['plat'],media=L['media'],cpm=r['cpm_inr'],users=r['monthly_users'],floor=fl5(r['cpm_inr']*k),k=k,ratio=round(ratio,2),outlier=outl))
    users=max(x['users'] for x in lines); big=max(lines,key=lambda x:x['users']); T=big['type']
    if p['id']=='jiotvplus': T='CTV'
    b=BASE[T]; main,side=p['l']; sig=p['s']
    sz=min(1.3,max(.6,1+.15*math.log10(5e6/users)))  # small services lean harder to their core fans
    labels=', '.join(SIG[s][0] for s in sig)
    # gender
    f=b['f']+sum(SIG[s][1]*sz for s in sig); gm=f"Started from {b['f']}% women for {T} and adjusted for {labels}."; gs='Estimated';gc='Medium' if users>=5e6 else 'Low';gsrc=['comscore' if T=='OTT' else 'iamai']
    if 'micro' in sig: gc='Low'; gm+=' Published microdrama reports disagree on gender, so confidence is low.'; gsrc=['micro2']
    if 'women' in p:
        v,w,t,s=p['women']; f=v*w+f*(1-w); gsrc=[s]
        if w==1: gm=t+', applied to users whose gender is known.'; gs='Known' if p['id']=='jiohotstar' else 'Estimated'; gc='High' if gs=='Known' else 'Medium'
        else: gm=gm[:-1]+'. '+t+'.'; gc='Low'
    u=b['u']; gm+=f" {u}% is left as Unknown because {'viewers share the TV' if T=='CTV' else 'many visitors are not signed in' if T=='Web' else 'some users never state it'}."
    gender=rnd([(100-u)*(100-f)/100,(100-u)*f/100,u])
    def mix(base,idx):
        v=list(base)
        for s in sig: v=[x*m**sz for x,m in zip(v,SIG[s][idx])]
        return v
    av=mix(b['a'],2); am=f"Started from the {T} age profile and adjusted for {labels}."; ac='Medium' if users>=1e7 and len(sig)<5 else 'Low'; asrc=[]
    if 'micro' in sig: am+=' Checked against Kantar: 29% of microdrama viewers are 25–34.'; asrc=['micro']
    if 'ages' in p:
        x=p['ages'][0]; r=sum(av[2:]); av=x+[q/r*(100-sum(x)) for q in av[2:]]; am='SimilarWeb, quoted by The Media Ant, gives 33% aged 18–24 and 35% aged 25–34. The older bands share the rest using the sports profile.'; asrc=['cric']; ac='Medium'
    if 'a25' in p:
        s=sum(av); av=[q/s*100 for q in av]; n=(av[1]+p['a25'][0])/2; k=(100-n)/(100-av[1]); av=[n if i==1 else q*k for i,q in enumerate(av)]; am+=' Averaged with a third-party figure of 36% aged 25–34.'; asrc=['zeed']
    iv=mix(b['i'],3); pr=big['cpm']/MED[big['type']]; tilt=[.5,.25,0,-.25,-.5]; iv=[x*pr**t for x,t in zip(iv,tilt)]
    im=f"Started from the {T} income profile and adjusted for {labels}, plus a small tilt for its price against other {big['type']} rows. No public source gives income per property."
    # geography
    ms=.14*b['m']
    for s in sig: ms*=SIG[s][4]
    if p.get('glob') and 'english' not in sig and 'micro' not in sig: ms*=1.15
    ms=min(.48,ms)
    def lf(lang,hi):
        if lang in main: return 1
        if lang in side: return .55
        if hi and 'Hindi' in main: return .6
        if 'English' in main: return .45
        return .05 if main==['Telugu'] else .15
    states=p.get('states')
    ml=dict(zip(METROS,['Marathi','Hindi','Kannada','Telugu','Tamil','Marathi','Bengali','Gujarati']))
    mw=[]
    for m in METROS:
        if 'English' in main and 'Hindi' not in main and len(main)==1: w=1
        else: w=lf(ml[m],m in('Mumbai','Pune','Ahmedabad','Delhi NCR'))
        if m=='Mumbai' and 'Hindi' in main: w=max(w,.9)
        if states and M2S[m] not in states: w*=.35
        if 'cityhindi' in sig and m in('Mumbai','Delhi NCR'): w*=1.3
        if 'finance' in sig and m in('Mumbai','Ahmedabad'): w*=1.35
        if 'tech' in sig and m in('Bengaluru','Hyderabad','Pune'): w*=1.4
        mw.append(MW[m]*w)
    t=sum(mw); metros={m:ms*w/t for m,w in zip(METROS,mw)}
    sw={}
    for s,(w,l) in ST.items():
        x=1 if ('English' in main and 'Hindi' not in main and len(main)==1) else lf(l,s in HINDI_OK)
        if states and s not in states: x*=.15
        sw[s]=w*x
    t=sum(sw.values()); sh={s:(1-ms)*w/t for s,w in sw.items()}
    for m in METROS: sh[M2S[m]]+=metros[m]
    flags=[]
    if p.get('glob'): flags.append(dict(k='global',t='Global app',d=p['glob']+' The CSV counts Indian users only, so it is kept and flagged.'))
    for x in lines:
        if x['outlier']: flags.append(dict(k='price',t='Price outlier',d=f"₹{x['cpm']} is {x['ratio']}× the {x['type']} median of ₹{MED[x['type']]:.0f}. The price is kept as quoted, the floor uses a deeper 30% cut, and it is marked for negotiation towards ₹{fl5(MED[x['type']]*1.25)}."))
    dflt=[x for x in lines if sum(r['type']==x['type'] and r['cpm_inr']==x['cpm'] for r in raw)>=8]
    for x in dflt: flags.append(dict(k='default',t='Default-looking price',d=f"8 of the 10 {x['type']} rows have exactly ₹{x['cpm']}, from small sites to very large ones. This looks like a filled-in default, not a real quote. The price is kept, but ask the seller to confirm it."))
    if len(lines)>1:
        d=' + '.join(f"“{x['src']}” ({x['type']}, row {x['row']})" for x in lines)
        flags.insert(0,dict(k='merged',t='Merged rows',d=f"One property, listed in the CSV as {d}. Total users is the larger figure, not the sum, because the overlap is unknown and adding them could count people twice."))
    for k,t,d in p.get('flag',[]): flags.append(dict(k=k,t=t,d=d))
    geo=(['National'] if not states else [])+['Top 8 metros']+(states or [])
    kn=lambda key,dflt: dict(zip(('st','cf','m','s'),(p[key][0],p[key][1],p[key][2],[p[key][3]]))) if key in p else dflt
    nt=lambda st,cf,m,s=[]:dict(st=st,cf=cf,m=m,s=s)
    low=users<5e6 or p.get('glob')
    F=dict(
     users=nt('Known','Medium',('Given in the CSV. ' if len(lines)==1 else 'Given in the CSV. The larger of the two rows is used. ')+(p['check'][0] if 'check' in p else 'No public figure was found to check it against.'),[p['check'][1]] if 'check' in p else []),
     cpm=nt('Known','Low' if any(x['outlier'] for x in lines) or dflt else 'High','Rate card given in the CSV.'+(' It may be a default value, so confirm it with the seller.' if dflt else '')+(' With two rows, the shown CPM is the user-weighted average of the lines that match your filters.' if len(lines)>1 else '')),
     floor=nt('Estimated','Low' if any(x['outlier'] for x in lines) or dflt else 'Medium','; '.join(f"{x['type']}: {int(round(x['k']*100))}% of ₹{x['cpm']}, rounded down to ₹{x['floor']}" for x in lines)+'. Rule: OTT 75%, CTV 80%, Web 65%, price outliers 70%.'),
     platform=kn('plat',nt('Estimated','Medium' if low else 'High','Taken from the CSV type and how the product is normally offered. Not checked on a live store page.')),
     media=nt('Estimated','Low' if p['id'] in('browsehere','jiostb','newsbytes','eenadu','learncbse') else 'Medium','Streaming services sell video. Websites sell display, plus video where the publisher runs its own video section.' if T!='CTV' else 'TV services sell video. Device or browser screens can also carry display.'),
     env=nt('Known' if p['id'] not in('aajtak','dramabox','sodareels','fundrama') else 'Estimated','High','Follows the CSV type.'+(' App is added because this row is a phone app.' if any('App' in x['env'] for x in lines) else '')),
     geo=nt('Estimated','Medium' if states or not low else 'Low','Tied to the states where its language and editions are based.' if states else 'Available across India with no regional limit.'),
     category=nt('Estimated','High' if not low else 'Medium','Assigned from what the service mainly carries. A property can have several.'),
     language=kn('lang',nt('Estimated','Low' if low else 'Medium' if len(main+side)>2 else 'High','Assigned from the language the service is published in. Not checked on a live listing.')),
     gender=nt(gs,gc,gm,gsrc),age=nt('Estimated',ac,am,asrc),income=nt('Estimated','Low',im),
     metro=nt('Estimated','Medium' if users>=1e7 and not p.get('glob') else 'Low',f"India's top 9 metros hold 14% of internet users (IAMAI-Kantar). That is raised ×{b['m']} for {T} and adjusted for {labels}, giving {round(ms*100)}%. Users are then spread across the 8 cities by city size and language.",['iamai']),
     affinity=nt('Estimated','Medium' if not low else 'Low','Tagged from content category and audience profile. A tag decides if a property matches; it does not cut reach.'))
    out.append(dict(id=p['id'],n=p['n'],type=T if len(lines)==1 else ' + '.join(dict.fromkeys(x['type'] for x in lines)),users=users,lines=lines,cat=p['c'],main=main,side=side,aff=p['af'],prem=bool(p.get('prem')),grp=p.get('grp') or p['id'],geo=geo,gender=gender,age=rnd(av),inc=rnd(iv),metros={k:round(v,5) for k,v in metros.items()},states={k:round(v,5) for k,v in sh.items()},flags=flags,f=F,conf=('Low' if 'Low' in(gc,ac) or low else 'Medium')))
assert used=={r['row'] for r in raw},'every CSV row must be used'
# checks
for x in out:
    assert sum(x['gender'])==sum(x['age'])==sum(x['inc'])==100
    assert all(l['floor']<=l['cpm'] for l in x['lines']); assert abs(sum(x['states'].values())-1)<.001
    assert set(x['main']+x['side'])<=set(LANGS) and not set(x['main'])&set(x['side'])
for k in('age','inc'):
    v=[tuple(x[k]) for x in out]; d={a for a in v if v.count(a)>1}; assert not d,d; print(k,'duplicate splits:',[(a,[x['n'] for x in out if tuple(x[k])==a]) for a in d])
v=[tuple(x['gender']+x['age']+x['inc']) for x in out]; assert len(set(v))==len(v),'no copied audience'
json.dump(dict(props=out,src=SRC,langs=LANGS,metros=METROS,m2s=M2S,med=MED,rows=len(raw)),open('data/properties.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
with open('data/properties_clean.csv','w',newline='',encoding='utf-8-sig') as fh:
    w=csv.writer(fh); w.writerow(['property','csv_rows','total_users','cpm_by_line','floor_by_line','environment','platform','media','category','main_languages','side_languages','geography','metro_share_pct','male','female','unknown','18-24','25-34','35-44','45-54','55+','premium','upper_middle','middle','lower_middle','value','affinities','flags','audience_confidence'])
    U=lambda x,k:'; '.join(dict.fromkeys(e for l in x['lines'] for e in l[k]))
    for x in out: w.writerow([x['n'],'; '.join(str(l['row']) for l in x['lines']),x['users'],'; '.join(f"{l['type']} {l['cpm']}" for l in x['lines']),'; '.join(f"{l['type']} {l['floor']}" for l in x['lines']),U(x,'env'),U(x,'plat'),U(x,'media'),'; '.join(x['cat']),'; '.join(x['main']),'; '.join(x['side']),'; '.join(x['geo']),round(sum(x['metros'].values())*100,1)]+x['gender']+x['age']+x['inc']+['; '.join(x['aff']),'; '.join(f['t'] for f in x['flags']),x['conf']])
for x in out: print(f"{x['n']:22}{x['users']/1e6:7.2f}M metro{sum(x['metros'].values())*100:5.1f} MFU{x['gender']} age{x['age']} inc{x['inc']} {x['conf']} {[f['k'] for f in x['flags']]} fl{[l['floor'] for l in x['lines']]}")
print(len(raw),'rows ->',len(out),'properties')
