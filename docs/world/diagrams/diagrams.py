"""Draws the world diagrams page (ages, Reaches, the melt). Usage: diagrams.py <out.html>

It writes the-torn-reach.html, beside it. ages-and-reaches.html is the user's frozen page: never overwrite it.
The words behind the pictures: docs/world/08-ages.md, "How to picture it".
"""
import sys

HEAD = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>The torn Reach</title>
<meta name="claude:search" content="An illustrated explainer of a fantasy world's cosmology, drawn in stone and ember colours. Diagrams show the world as a stepped mountain of past ages, a four-panel storyboard of how an age ends, and the ways down to older steps. Ends with open questions. Also: worldbuilding storyboard, magic system diagram.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Alegreya:wght@400;700&display=swap">
<style>:root{{color-scheme:dark}}*{{box-sizing:border-box;min-width:0}}body{{margin:0;background:#1a1614;color:#e9dfcd;font:18px/1.5 Alegreya,Georgia,serif;overflow-x:clip}}
section,header{{padding:clamp(28px,4vw,56px) max(5vw,16px)}}section>*,header>*{{max-width:1120px;margin-inline:auto}}
section:nth-of-type(odd){{background:#26201c}}h1{{font-size:clamp(34px,5vw,50px);line-height:1.05;margin:0 auto 10px}}h2{{font-size:clamp(26px,3.4vw,34px);line-height:1.1;margin:0 auto 12px}}h3{{font-size:21px;margin:10px 0 2px}}p{{margin-block:0 12px}}section>p,header>p{{max-width:1120px}}section>p>span,header>p>span{{display:block;max-width:68ch}}
svg{{display:block;width:100%;height:auto;font-family:Alegreya,Georgia,serif}}.scroll{{overflow-x:auto}}.wide{{min-width:720px}}
ol.story{{list-style:none;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:22px}}@media(max-width:1100px){{ol.story{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}@media(max-width:520px){{ol.story{{grid-template-columns:minmax(0,1fr)}}}}
.two{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:26px}}figure{{margin:0}}.pin{{display:grid;grid-template-columns:minmax(0,560px) minmax(0,300px);gap:26px 48px;align-items:end;margin-bottom:20px}}@media(max-width:760px){{.pin{{grid-template-columns:minmax(0,1fr)}}.pin figure+figure{{max-width:300px}}}}figcaption{{padding-top:8px}}
dl{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:20px 34px;margin-block:0}}dl.pair{{grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr))}}dt{{font-weight:700;font-size:20px;color:#ffb25c}}dd{{margin:0}}ul{{padding-left:20px}}li{{margin-bottom:8px}}ol.story li{{margin:0}}small{{font-size:15px;color:#b9ab95}}</style>"""
STONE=["#6f665c","#5c544c","#4c453f","#3e3833","#322d29"]
SL,HE,EM,LF="#8c8ccc","#ccb484","#9c7a2e","#ffb25c"
def t(x,y,s,size=15,a="middle",c="#e9dfcd",w=400,extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{a}" fill="{c}" font-weight="{w}" {extra}>{s}</text>'
def house(x,y,s=1):
    return f'<path d="M{x} {y}v{-11*s}l{9*s} {-9*s}l{9*s} {9*s}v{11*s}z" fill="#a8957c"/><rect x="{x+7*s}" y="{y-7*s}" width="{4*s}" height="{7*s}" fill="{LF}"/>'
def man(x,y,c="#e9dfcd",s=1):
    return f'<g stroke="{c}" stroke-width="{2.2*s}" stroke-linecap="round" fill="none"><circle cx="{x}" cy="{y-17*s}" r="{2.6*s}" fill="{c}"/><path d="M{x} {y-14*s}v{7*s}l{-3*s} {7*s}m{3*s} {-7*s}l{3*s} {7*s}M{x-4*s} {y-9*s}l{4*s} {-3*s}l{4*s} {3*s}"/></g>'
def reach(x,y,rx,ry,c,op=.55,barrier=True):
    b=f'<ellipse cx="{x}" cy="{y}" rx="{rx+8}" ry="{ry+7}" fill="none" stroke="{c}" stroke-width="1.6" stroke-dasharray="5 5"/>' if barrier else ''
    return b+f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{c}" opacity="{op}"/><ellipse cx="{x}" cy="{y-ry*.35}" rx="{rx*.62}" ry="{ry*.28}" fill="#fff" opacity=".13"/>'
def slab(x,y,w,h,c,blobs=()):
    i=f"c{x}{y}{w}"
    s=f'<clipPath id="{i}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/><g clip-path="url(#{i})">'
    for bx,by,rx,ry,bc in blobs: s+=f'<ellipse cx="{bx}" cy="{by}" rx="{rx}" ry="{ry}" fill="{bc}" opacity=".34"/>'
    return s+f'</g><rect x="{x}" y="{y}" width="{w}" height="4" fill="#fff" opacity=".18"/>'
def svg(w,h,body,label,cls=""):
    import re
    def split(m):
        d=re.findall(r"M[^M]+",m.group(1)); return "".join(f'<path d="{x}"{m.group(2)}/>' for x in d)
    body=re.sub(r'<path d="([^"]+)"([^>]*marker-end="url\(#ar\)")/>',split,body)
    return f'<svg class="{cls}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}"><defs><marker id="ar" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#e9dfcd"/></marker></defs>{body}</svg>'
GR,RD,BL="#7fa08c","#b0705a","#6d8fa8"
ICE="#c9dcea"
flame=lambda x,y,s=1:f'<path d="M{x} {y-36*s}c{10*s} {12*s} {13*s} {20*s} {13*s} {26*s}a{13*s} {13*s} 0 0 1 {-26*s} 0c0 {-8*s} {8*s} {-12*s} {13*s} {-26*s}z" fill="{LF}"/>'
# (a) the stair, the torn Reach and the world that fell
DR,RP="#7d5a78","#c98a9a"
def crude(x,y,w,h,c): return f'<path d="M{x} {y+8}L{x+w*.2} {y}L{x+w*.45} {y+9}L{x+w*.7} {y+1}L{x+w} {y+10}L{x+w*.96} {y+h-12}L{x+w*.6} {y+h}L{x+w*.3} {y+h-9}L{x+w*.05} {y+h-2}z" fill="{c}"/>'
def dead(x,y,k=1): return f'<path d="M{x} {y}v{-30*k}M{x} {y-14*k}l{-9*k} {-9*k}M{x} {y-19*k}l{9*k} {-10*k}" stroke="#1f1b18" stroke-width="{2.6*k}" fill="none"/>'
def towers(x,y,k=1,c="#b9a6d6"): return f'<path d="M{x} {y}v{-14*k}l{5*k} {-9*k}l{5*k} {9*k}v{-8*k}l{6*k} {-15*k}l{6*k} {15*k}v{6*k}l{5*k} {-10*k}l{5*k} {10*k}v{16*k}z" fill="{c}"/>'
b='<rect width="960" height="900" fill="#211c19"/>'
b+=slab(330,150,430,60,STONE[0],[(400,184,45,16,BL),(690,184,50,16,HE)])+slab(250,210,430,60,STONE[1],[(304,244,36,15,GR),(620,244,40,16,RD)])
b+='<rect x="170" y="270" width="430" height="80" fill="#120f0d"/><rect x="170" y="270" width="430" height="80" fill="none" stroke="#d98a72" stroke-width="2" stroke-dasharray="8 7"/>'
b+=slab(90,350,430,60,STONE[2])+slab(50,410,430,60,STONE[3])+crude(20,472,440,64,STONE[4])
b+=t(400,140,"The Tread",20,"middle",w=700)+t(410,246,"The last age",16)+t(300,317,"the gap",18,c="#d98a72")+t(280,386,"The giants’ age",16)+t(250,446,"Older ages",16)+t(235,510,"The first step",16)
b+=house(600,150)+house(712,150)+man(660,150)
b+=f'<path d="M500 150H548V270l-8 9l-7 -12l-9 14l-8 -11l-8 9l-8 -10z" fill="{ICE}" opacity=".9"/>'
for x in (478,532): b+=f'<path d="M{x} 150q19 -28 38 0z" fill="#59664f"/><rect x="{x+15}" y="138" width="8" height="12" fill="#211c19"/>'
for y in (190,216,242):
    for x in (511,524,537): b+=man(x,y,"#3a332e",.85)
# pieces of the city, hanging
b+=f'<path d="M536 322l34 -4l22 5l-9 11l-32 2z" fill="{ICE}"/>'+man(563,319,LF,1.05)+f'<path d="M500 303l22 -3l8 5l-12 7z" fill="{ICE}"/>'+towers(502,302,.45)+f'<path d="M566 291l24 -2l4 6l-14 6z" fill="{ICE}"/>'+towers(570,291,.45)
for k,(o,w1,d) in enumerate([(-10,3,""),(0,3.6,""),(10,3,""),(18,2,"26 16")]):
    b+=f'<path d="M{562+o} 336C{562-o*1.3} 440 {562+o} 540 {562-o*.3} 630S{562+o} 720 {562-o} 758" fill="none" stroke="{RP}" stroke-width="{w1}" stroke-dasharray="{d}"/>'
b+=f'<g transform="rotate(5 570 790)">'+towers(520,762,1.25)+towers(575,762,1.25)+f'<path d="M360 760H780L754 780L772 798L748 832H390L366 802L384 784z" fill="{DR}"/><path d="M360 760H780" stroke="#a98aa5" stroke-width="4"/></g>'
b+=t(575,808,"The world that fell",18,w=700)
b+='<path d="M20 560H500" stroke="#b9ab95" stroke-width="1.4" stroke-dasharray="4 7"/>'+t(30,584,"below this, no laws were ever made",15,"start",c="#b9ab95")+'<path d="M300 700V800" stroke="#a98aa5" stroke-width="2.4" marker-end="url(#ar)"/>'+t(284,744,"still falling",15,"end",c="#c9a5c4")+t(284,764,"through the Drop",15,"end",c="#c9a5c4")
b+='<path d="M120 34C118 120 132 200 152 268" fill="none" stroke="#e9dfcd" stroke-width="2" stroke-dasharray="3 8" marker-end="url(#ar)"/><path d="M150 288l16 -9l14 7l2 15l-14 9l-17 -6z" fill="#8a7f72"/>'+t(140,60,"things fall from somewhere above,",15,"start")+t(140,80,"and a few snag on the torn edge",15,"start")
def lead(y,x1,lines,c="#e9dfcd",y1=None):
    p=f"M{x1} {y1}L770 {y}H784" if y1 else f"M{x1} {y}H784"
    return f'<path d="{p}" fill="none" stroke="{c}" stroke-width="1.2"/>'+"".join(t(792,y+5+19*i,l,15,"start",c) for i,l in enumerate(lines))
b+=lead(228,552,["Stillreach: the human","layer, still whole, with","the Watch in it"],ICE)+lead(296,598,["broken pieces of the","elves’ city, hanging"],"#b9a6d6")+lead(352,592,["the commander, on","the throne"],LF,328)+lead(500,584,["the threads: the torn","Reach itself, stretched"],RP)+lead(716,640,["the rest of the city, and","those who fled into it"],"#b9a6d6")
hero=svg(960,900,b,"The stair, with a gap under the last age. Stillreach is a solid shaft beside the Tread and the last age, and only broken pieces of the elves’ city hang in the gap below it, with the commander’s throne on one. Threads run from there down past the first step to the world that fell, which carries the rest of the city. Something falling from above has snagged on the torn edge of the gap.","wide")
def panel(n):
    b='<rect width="300" height="230" fill="#211c19"/>'
    old=slab(20,192,260,28,STONE[3],[(80,206,50,11,GR),(210,206,50,11,RD)])
    world=slab(20,160,260,32,STONE[0] if n<3 else STONE[2])
    if n==1: b+=old+world+house(70,160)+house(135,160)+house(200,160)+reach(60,72,34,18,SL)+reach(150,48,40,20,EM,.75)+reach(240,72,34,18,HE)
    if n==2: b+=old+world+house(70,160)+house(200,160)+f'<circle cx="150" cy="66" r="42" fill="{EM}"/><path d="M122 66q28 -26 56 0q-28 26 -56 0z" fill="#211c19"/><circle cx="150" cy="66" r="9" fill="{LF}"/>'+reach(48,92,28,15,SL,.5,False)+reach(252,92,28,15,HE,.5,False)+f'<path d="M72 84L102 74" stroke="{SL}" stroke-width="3" marker-end="url(#ar)"/><path d="M228 84L198 74" stroke="{HE}" stroke-width="3" marker-end="url(#ar)"/>'
    if n==3:
        b+=old+world+f'<path d="M20 160V128q30 -26 62 -10t66 -12t66 10t66 2V160z" fill="{EM}"/><path d="M20 160V136q40 -24 84 4t80 20z" fill="{SL}" opacity=".8"/><path d="M280 160V126q-40 -18 -76 10t-60 24z" fill="{HE}" opacity=".8"/>'
        b+='<path d="M70 182V146M230 182V146" stroke="#e9dfcd" stroke-width="2.4" marker-end="url(#ar)"/><path d="M150 40V84" stroke="#e9dfcd" stroke-width="2.4" marker-end="url(#ar)"/>'.replace("V146M230 182V146","V146M230 182V146")
        b+=t(150,30,"the Reaches",15)+t(150,181,"the old world",15)
    if n==4:
        b+=old+world+slab(20,128,260,32,STONE[0],[(70,146,60,14,SL),(150,142,50,12,EM),(236,146,56,14,HE)])
        b+=man(118,128)+man(138,128)+man(180,128)+flame(159,128,.7)+reach(236,66,18,10,GR,.5)
        b+=t(150,181,"the age that ended",15)
    return svg(300,230,b,f"Storyboard panel {n}")
P=[("While an age lasts","Each people’s Reach lies beside the Tread, behind its own barrier."),("Near the end","The strongest people’s god wakes and pulls the other Reaches in."),("The melt","The barriers fail. The Reaches run together and draw the life and magic out of the old world."),("The setting","The mixture sets as new ground: a new Tread. What’s left of the old age lies beneath it.")]
story="".join(f'<li>{panel(i+1)}<h3>{h}</h3><p>{p}</p></li>' for i,(h,p) in enumerate(P))
# crossing: the same spot, but the ground is only half remembered
b='<rect width="960" height="380" fill="#211c19"/>'
b+=f'<path d="M20 310V262q100 -56 220 -22t210 -4V310z" fill="{STONE[0]}"/>'
b+=''.join(f'<path d="M{x} {y}l-5 16" stroke="{BL}" stroke-width="1.6" opacity=".7"/>' for x,y in [(50+(i*97)%410,126+(i*59)%84) for i in range(26)])
b+=house(96,248,2.2)+house(176,236,2.2)+house(352,248,2.2)+flame(306,247,.8)+man(262,243,s=1.6)
b+='<path d="M510 310V250L560 215L612 232L716 70L790 176L836 150L940 258V310z" fill="#56626c"/><path d="M716 70L684 120L702 112L716 128L732 108L748 116z" fill="#c9dcea"/>'
b+='<path d="M510 310V268q110 -30 215 -8t215 6V310z" fill="#39424a"/>'
b+=f'<g fill="#7e93a3"><path d="M556 264v-60l12 -18l12 18v60zM590 262v-88l14 -20l14 20v88zM862 268v-52l12 -18l12 18v52z"/></g>'+flame(712,258,.8)+man(662,256,ICE,1.6)
b+='<path d="M268 200C340 90 560 90 656 212" fill="none" stroke="#e9dfcd" stroke-width="2" stroke-dasharray="6 6" marker-end="url(#ar)"/>'+t(440,92,"the same spot",17)
b+=t(235,340,"Our age",19,w=700)+t(235,362,"a hill, in the rain",16)+t(725,340,"The last age",19,w=700)+t(725,362,"a mountain, in the snow",16)
cross=svg(960,380,b,"One spot in two ages. In ours it is a wet hill with a village. In the last age it is a snowy mountain under tall ruins. The same fire burns in both.","wide")
# one barrow, two ages: the barrow is the same drawing, and a pin runs through both
def barrow(x,y,k=1,broken=True):
    s=f'<path d="M{x-80*k} {y}C{x-62*k} {y-74*k} {x+62*k} {y-74*k} {x+80*k} {y}z" fill="#74805f"/><path d="M{x-22*k} {y}v{-36*k}h{44*k}v{36*k}z" fill="#15110f"/><path d="M{x-29*k} {y}v{-43*k}h{58*k}v{43*k}h{-7*k}v{-36*k}h{-44*k}v{36*k}z" fill="#b9ab95"/>'
    if broken: return s+f'<path d="M{x-22*k} {y}v{-36*k}h{15*k}l{5*k} {13*k}l{-9*k} {9*k}l{5*k} {14*k}z" fill="#8d8172"/><path d="M{x+30*k} {y+5*k}l{5*k} {-13*k}l{19*k} {3*k}l{4*k} {10*k}zM{x+4*k} {y+6*k}l{8*k} {-8*k}l{9*k} {8*k}z" fill="#8d8172"/>'
    return s+f'<rect x="{x-22*k}" y="{y-36*k}" width="{44*k}" height="{36*k}" fill="#8d8172"/><path d="M{x} {y-36*k}v{36*k}" stroke="#5c544c" stroke-width="{2*k}"/>'
def age2(y,new,h=200,i="a"):
    s=f'<clipPath id="an{i}"><rect x="0" y="{y}" width="480" height="{h}"/></clipPath><g clip-path="url(#an{i})">'
    if new: return s+f'<rect x="0" y="{y}" width="480" height="{h}" fill="#3d4a54"/><path d="M0 {y+150}q130 -62 250 -30t230 -6V{y+h}H0z" fill="#59664f"/><path d="M0 {y+165}H480V{y+h}H0z" fill="#4b5743"/>'+"".join(f'<path d="M{(19+i*53)%480} {y+12+(i*37)%76}l-5 15" stroke="{BL}" stroke-width="1.6"/>' for i in range(20))+house(52,y+165,2)+house(400,y+165,2)+man(360,y+168,s=1.5)+'</g>'
    return s+f'<rect x="0" y="{y}" width="480" height="{h}" fill="#34373a"/><path d="M40 {y+h}L190 {y+46}L250 {y+92}L330 {y+18}L480 {y+150}V{y+h}z" fill="#50565b"/><path d="M330 {y+18}L296 {y+50}L316 {y+46}L330 {y+60}L346 {y+42}L364 {y+50}z" fill="{ICE}"/><path d="M0 {y+165}H480V{y+h}H0z" fill="#464441"/>'+dead(64,y+167,1.8)+dead(112,y+167,1.3)+dead(428,y+167,1.9)+'</g>'
b='<rect width="480" height="560" fill="#211c19"/>'+age2(80,True,i="a")+age2(312,False,i="b")
b+=f'<path d="M240 60V536" stroke="{ICE}" stroke-width="7"/><path d="M234 530h12l-6 22z" fill="{ICE}"/><ellipse cx="240" cy="56" rx="30" ry="10" fill="{ICE}"/>'
b+=barrow(240,245)+barrow(240,477)
b+=t(240,32,"Stillreach, holding it like a pin",20,c=ICE)+t(14,106,"Our world",21,"start",w=700)+t(14,338,"The last age",21,"start",w=700)+t(466,302,"one barrow, one broken door",17,"end",c=LF)
pin=svg(480,560,b,"One barrow standing in two ages, with Stillreach drawn as a long pin through both. In our world it stands among green hills and houses, in the rain. In the last age the same barrow stands under a snowy mountain among dead trees. Its door is broken in both.")
b='<rect width="300" height="330" fill="#211c19"/>'
for k,(y,br,sk,gd,n) in enumerate([(14,True,"#3d4a54","#4b5743","Our world"),(160,False,"#34373a","#464441","The last age")]):
    b+=f'<rect x="0" y="{y}" width="300" height="130" fill="{sk}"/><rect x="0" y="{y+104}" width="300" height="26" fill="{gd}"/>'+barrow(160,y+106,.9,br)+t(10,y+24,n,18,"start",w=700)
b+='<path d="M70 44L270 280M270 44L70 280" stroke="#d98a72" stroke-width="5" opacity=".85"/>'+t(150,316,"not two barrows",19,c="#d98a72",w=700)
notpin=svg(300,330,b,"Crossed out: two separate barrows, one in each age. One has a broken door and the other is whole.")
# the two maps don't line up: equal lengths, shifted
b='<rect width="960" height="400" fill="#211c19"/>'
b+=slab(250,120,670,46,STONE[0])+slab(40,276,670,46,"#56626c")
b+='<path d="M250 86V350M710 86V350" stroke="#e9dfcd" stroke-width="1.2" stroke-dasharray="3 6" opacity=".7"/>'
b+=f'<path d="M40 276H190V292q-75 14 -150 0z" fill="{BL}"/>'
for x in (300,345,390): b+=f'<path d="M{x} 120q18 -26 36 0z" fill="#59664f"/><rect x="{x+14}" y="109" width="8" height="11" fill="#211c19"/>'
b+=house(560,120,1.5)+man(500,120,s=1.4)+house(760,120,1.5)+house(830,120,1.5)+man(804,120,s=1.4)
b+='<path d="M430 276v-26h9v26zM452 276v-18h9v18zM600 276v-34h11v34z" fill="#7e93a3"/>'+man(500,276,ICE,1.4)+man(206,276,ICE,1.4)
b+='<path d="M500 174V240M524 240V174" stroke="#e9dfcd" stroke-width="2.4" marker-end="url(#ar)"/>'
b+=f'<path d="M224 262H282" stroke="{ICE}" stroke-width="2.4" marker-end="url(#ar)"/>'
b+='<path d="M815 176V226" stroke="#b9ab95" stroke-width="2.4" stroke-dasharray="6 6"/><path d="M805 234l20 20m0 -20l-20 20" stroke="#d98a72" stroke-width="3"/>'
b+=t(145,232,"nothing above it",16)+t(815,280,"nothing below it",16)
b+=t(480,56,"Our age",19,w=700)+t(375,380,"The last age",19,w=700)
b+=t(145,346,"a lost region",17,c=LF)+t(815,78,"a new region",17,c=LF)+t(480,212,"cross here",16,"end")
maps=svg(960,400,b,"Two ages drawn as layers of equal length, one shifted sideways. Where they overlap you can cross. A lost region of the old age has nothing above it; a new region of ours has nothing below it.","wide")
# (c) how the steps differ, going down
b='<rect width="960" height="330" fill="#211c19"/>'
def cell(x,sky,ground,name,lines): return f'<rect x="{x}" y="20" width="215" height="200" fill="{sky}"/><rect x="{x}" y="170" width="215" height="50" fill="{ground}"/>'+t(x+107,248,name,18,w=700)+"".join(t(x+107,272+20*i,l,15) for i,l in enumerate(lines))
tree=lambda x,y,c="#59664f":f'<path d="M{x} {y}v-20" stroke="#4a3a2a" stroke-width="4"/><circle cx="{x}" cy="{y-30}" r="15" fill="{c}"/>'
b+=cell(20,"#4a5a66","#59664f","The Tread",["alive"])+house(50,170,1.6)+man(110,170,s=1.2)+tree(150,170)+tree(192,170)
b+=cell(255,"#3c3f42","#4c4a47","The last age",["our land, the colour gone;","nothing new grows"])+dead(290,170,1.4)+dead(330,170,1.1)+dead(440,170,1.3)+'<path d="M352 170v-52l8 -7v20h9v-10l9 7v42z" fill="#6f7276"/>'+tree(408,170,"#6b7a5a")
b+=cell(490,"#2c2b2b","#3e3833","The giants’ age",["near bare stone,","and enormous empty halls"])+'<path d="M530 170V52h134v118h-34V92h-66v78z" fill="#57504a"/>'+man(686,170,s=.8)
b+=cell(725,"#1d1b1e","#1d1b1e","Older still",["shapes and laws","go missing"])+'<path d="M725 178q34 -22 62 -4t52 -8t48 10t53 -6V220H725z" fill="#38323a"/><path d="M770 150q14 -44 42 -22t-8 34z" fill="#4a424c"/><path d="M850 118l34 -16l20 22l-30 14z" fill="#443c46"/><path d="M800 78q22 -18 40 2" stroke="#4a424c" stroke-width="5" fill="none"/>'
down=svg(960,330,b,"Four scenes going down the stair. The Tread is green and lived in. The last age has the same land without colour, dead trees and one old living tree. The giants’ age is bare stone with a huge empty hall. Older ages have shapes that no longer make sense.","wide")
# (b) four endings
def ending(n):
    b='<rect width="300" height="250" fill="#211c19"/>'; gx=[30,60,90,120]
    st=lambda top=STONE[0]:slab(110,84,150,28,top)+slab(85,112,150,28,STONE[1])
    lo=lambda y=172:slab(40,y,150,28,STONE[2])+slab(20,y+28,150,28,STONE[3])
    hole='<rect x="62" y="142" width="150" height="28" fill="none" stroke="#d98a72" stroke-width="1.6" stroke-dasharray="6 5"/>'
    if n==1:
        b+=st()+lo()+hole+house(140,84)+house(190,84)+man(228,84,s=.8)
        for x,y,c in [(60,40,SL),(130,30,HE),(215,34,GR)]: b+=reach(x,y,22,11,c,.35,False)
        b+=f'<path d="M50 54C20 90 24 130 58 152" fill="none" stroke="{SL}" stroke-width="2.4" marker-end="url(#ar)"/><path d="M236 42C284 74 278 130 216 154" fill="none" stroke="{GR}" stroke-width="2.4" marker-end="url(#ar)"/><path d="M190 170C214 190 220 206 220 232" fill="none" stroke="#b9ab95" stroke-width="2" stroke-dasharray="5 5" marker-end="url(#ar)"/>'+t(232,214,"the Drop",14,"start",c="#c9a5c4")
    if n==2:
        b+='<g transform="rotate(16 190 90)">'+slab(125,54,150,26,DR)+slab(110,82,150,26,STONE[0])+slab(95,110,150,26,STONE[1])+'</g><g transform="rotate(-11 110 190)">'+slab(40,172,140,26,STONE[2])+slab(24,200,140,26,STONE[3])+'</g>'
        b+='<path d="M262 160V226" stroke="#e9dfcd" stroke-width="2.4" marker-end="url(#ar)"/><path d="M200 186V236" stroke="#e9dfcd" stroke-width="2.4" marker-end="url(#ar)"/>'
    if n==3:
        b+=st()+lo()+hole+house(140,84)+house(190,84)+man(228,84,s=.8)+man(204,168,LF,.95)
        b+='<rect x="135" y="30" width="150" height="28" fill="none" stroke="#b9ab95" stroke-width="1.6" stroke-dasharray="3 5"/>'+t(210,49,"the next age: too much",13,c="#b9ab95")
        b+=f'<path d="M204 172C200 196 212 214 206 240" fill="none" stroke="{RP}" stroke-width="2.6"/>'
    if n==4:
        b+='<g transform="translate(0 28)">'+st()+house(140,84)+house(190,84)+man(228,84,s=.8)+'</g>'+lo(168)
        for x in (92,114,136,158,180): b+=f'<path d="M{x} 156L{x+7} 182M{x+7} 156L{x} 182" stroke="{ICE}" stroke-width="2.6"/>'
        b+=man(212,196,LF,1.0)+slab(130,58,150,26,STONE[0],[(170,72,30,10,SL),(236,72,30,10,GR)]).replace('opacity=".18"','opacity=".3"')
        b+=t(205,48,"new ages can come",13,c="#b9ab95")+f'<path d="M232 206V222M232 230V240" stroke="{RP}" stroke-width="2.6"/>'
    return svg(300,250,b,f"Ending {n}")
EN=[("1. The Empire wins","All the magic drains out through the gap, like a bath emptying. Then they shut it: a locked door, not a mended wall. There’s no magic, and there are no more ages."),("2. The stair falls","The fallen land on top, or a melt runs wild. Either is too much weight, and every age goes into the Drop."),("3. The gap stays open","Both are stopped, and our world lives, until the next melt brings it all down. The hero decides who keeps the throne."),("4. The hero seals the gap","He binds the stair together and never leaves. New ages can come. All the fallen are lost.")]
endings="".join(f'<li>{ending(i+1)}<h3>{h}</h3><p>{p}</p></li>' for i,(h,p) in enumerate(EN))
# the peoples: when each was born, and when each stood highest
b='<rect width="960" height="430" fill="#211c19"/>'; CX=[150,310,470,630,790]
for i,n in enumerate(["Primordial ages","The giants’ age","The elder age","The last age","The Tread"]): b+=f'<rect x="{CX[i]}" y="60" width="152" height="330" fill="{STONE[3-min(i,3)] if i<4 else STONE[0]}" opacity=".35"/>'+t(CX[i]+76,44,n,16,w=700 if i==4 else 400)
def life(y,c,thin,peak,name):
    return t(136,y+6,name,17,"end",w=700)+f'<rect x="{thin[0]}" y="{y-3}" width="{thin[1]-thin[0]}" height="6" rx="3" fill="{c}" opacity=".8"/><rect x="{peak[0]}" y="{y-15}" width="{peak[1]-peak[0]}" height="30" rx="4" fill="{c}"/>'
b+=life(100,RD,(160,930),(160,296),"Dragons")+t(550,90,"most live on older steps",14)+t(866,90,"almost none left",14)
b+=life(180,HE,(350,930),(350,452),"Giants")+t(866,170,"now the dwarves",14)
b+=life(260,DR,(420,930),(480,612),"Elves")+t(866,250,"the few who left",14)+t(546,266,"at their height",14)
b+=f'<path d="M590 276C606 300 612 322 612 346" fill="none" stroke="#a98aa5" stroke-width="3" stroke-dasharray="6 6" marker-end="url(#ar)"/>'+t(612,372,"the rest fell with their world",14,c="#c9a5c4")
b+=life(330,LF,(660,930),(800,930),"Humans")+t(710,318,"a minor people",14)
b+=f'<path d="M306 60V390" stroke="{ICE}" stroke-width="2" stroke-dasharray="5 5"/>'+t(306,412,"Death is made",15,c=ICE)
peoples=svg(960,430,b,"A timeline of four peoples across five ages. Dragons are oldest. Giants peak in their own age and live on as dwarves. Elves are born in the giants’ age, peak in the next, and most fall with their world. Humans begin in the last age and are at their height now.","wide")
head=HEAD.replace("{{","{").replace("}}","}")
import re
head=re.sub(r'content="An illustrated.*?"','content="An illustrated explainer of a fantasy world\'s cosmology in stone and ember colours. Diagrams show a stair of past worlds with a torn magical realm beside it, four possible endings, how older worlds differ, and how an age ends. Also: worldbuilding storyboard, magic system diagram."',head)
html=head+f'''</head><body>
<header><h1>The torn Reach</h1><p><span>Each age is a step, as large as our world, and it’s still there. One step is missing. It was the elves’, and when it fell it tore their Reach, Stillreach, in two.</span></p><div class="scroll">{hero}</div><p><span>The threads are what’s left of the torn Reach, stretched and still refusing to part. The fallen climb them. They mean to pull the two halves together, which would sling their world up outside the stair and on to the top of ours.</span></p></header>
<section><h2>Where it could end</h2><ol class="story">{endings}</ol><p><span>A direction, not a decision. The stair has a hole in it, and every age adds weight: it can’t bear another unless the gap is sealed.</span></p></section>
<section><h2>What older steps are like</h2><div class="scroll">{down}</div><p><span>Nothing new can begin on an old step: no seed sprouts, no child is conceived, no Reach forms. They get stranger a little at a time, because each lacks the laws made after it. The gap is different. It’s torn and sudden, and reality isn’t there at all.</span></p></section>
<section><h2>How Reaches become the next step</h2><ol class="story">{story}</ol><p><span>A Reach is one people’s picture of the world. When every picture runs together, what’s left is one picture that everybody shares, and a picture everybody shares is what “real” means here.</span></p></section>
<section><h2>Crossing to an older age</h2><div class="scroll">{cross}</div><p><span>You cross where the steps wear thin, or along a Reach that runs through both ages. You stay in the same spot. It’s what remains of that age, not the past itself, so its history can’t be changed. The well is the same, the hill is a mountain, and the river is gone.</span></p></section>
<section><h2>One barrow, two ages</h2><div class="pin"><figure>{pin}<figcaption>It’s one barrow, not a copy. Break its door in our world and it’s broken in the last age too.</figcaption></figure><figure>{notpin}<figcaption><b>Not this.</b> A mirror or a copy could stay whole when the other breaks.</figcaption></figure></div><p><span>A Reach that lasts works like a pin through both ages. What it holds doesn’t melt, and the new ground sets around it. Only what it holds is shared: everything around the barrow belongs to its own age. The barrow was never lifted up, and it isn’t inside Stillreach. It’s in the world, held from there. </span><span><b>Suggested, not settled yet:</b> that a change in one age shows in the other, and that the barrow crumbles in our world if the Reach goes.</span></p></section>
<section><h2>The two maps don’t line up</h2><div class="scroll">{maps}</div><dl class="pair"><div><dt>A lost region</dt><dd>It’s in the old age and not in ours. With nothing above it, there’s no way home from here: you walk back to where the maps overlap.</dd></div><div><dt>A new region</dt><dd>It’s in our age and matches nothing in any other. With nothing below it, there are no barrows and no old magic.</dd></div></dl></section>
<section><h2>When each people was born, and when it stood highest</h2><div class="scroll">{peoples}</div><p><span>The thick part is a people’s height. The thin part is the rest of its life.</span></p></section>
<section><h2>Who wants what</h2><dl class="pair"><div><dt>The heads of the Empire</dt><dd>To be the last age. They’ll gather every Reach, drain all the magic out through the gap, and shut it. Gathering them drops the barriers for a moment.</dd></div><div><dt>The fallen’s great powers</dt><dd>That moment, and the throne, so they can land on top of our world. Most of their people think they’re only going home.</dd></div><div><dt>Those who build upward</dt><dd>More ages, sooner, to reach whatever is above. They’ll use the Empire, then betray it. A smaller force, with no name yet. What waits there isn’t what they believe.</dd></div><div><dt>The hero</dt><dd>A soldier, who can choose a side, stop them all, or take the throne himself.</dd></div></dl></section>
<section><h2>Is this a Reach or an older age?</h2><dl class="pair"><div><dt>An older age: “I know this place”</dt><dd>Our world with things missing. Nearly the same hills, under someone else’s ruins, and nothing young anywhere.</dd></div><div><dt>A Reach: “This isn’t a place”</dt><dd>One people’s obsession, made solid. No map matches it, and one idea rules everything: only cold, only stone, only fire.</dd></div></dl></section>
<section><h2>Still open</h2><ul><li>If the Empire wins and the magic drains away, what happens to the commander on the throne and his soldiers?</li><li>If the hero stops everyone but leaves the gap open, do the dead keep walking?</li><li>If you walk into a barrow that stands in two ages, which one do you walk out into?</li><li>Who carries word between the fallen elves and the heads of the Empire?</li></ul></section></body></html>'''
open(sys.argv[1],"w",encoding="utf-8").write(html)
