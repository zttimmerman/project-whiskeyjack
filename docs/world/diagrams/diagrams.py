"""Draws the world diagrams page (ages, Reaches, the melt). Usage: diagrams.py <out.html>

It writes the-stair-and-the-rope.html, beside it. ages-and-reaches.html is the user's frozen page: never overwrite it.
The words behind the pictures: docs/world/08-ages.md, "How to picture it".
"""
import sys

HEAD = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Steps and Reaches</title>
<meta name="claude:search" content="An illustrated explainer of a fantasy world's cosmology, drawn in stone and ember colours. Diagrams show the world as a stepped mountain of past ages, a four-panel storyboard of how an age ends, and the ways down to older steps. Ends with open questions. Also: worldbuilding storyboard, magic system diagram.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Alegreya:wght@400;700&display=swap">
<style>:root{{color-scheme:dark}}*{{box-sizing:border-box;min-width:0}}body{{margin:0;background:#1a1614;color:#e9dfcd;font:18px/1.5 Alegreya,Georgia,serif;overflow-x:clip}}
section,header{{padding:clamp(28px,4vw,56px) max(5vw,16px)}}section>*,header>*{{max-width:1120px;margin-inline:auto}}
section:nth-of-type(odd){{background:#26201c}}h1{{font-size:clamp(34px,5vw,50px);line-height:1.05;margin:0 auto 10px}}h2{{font-size:clamp(26px,3.4vw,34px);line-height:1.1;margin:0 auto 12px}}h3{{font-size:21px;margin:10px 0 2px}}p{{margin:0 0 12px}}section>p,header>p{{max-width:1120px}}section>p>span,header>p>span{{display:block;max-width:68ch}}
svg{{display:block;width:100%;height:auto;font-family:Alegreya,Georgia,serif}}.scroll{{overflow-x:auto}}.wide{{min-width:720px}}
ol.story{{list-style:none;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:22px}}@media(max-width:1100px){{ol.story{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}@media(max-width:520px){{ol.story{{grid-template-columns:minmax(0,1fr)}}}}
.two{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:26px}}figure{{margin:0}}figcaption{{padding-top:8px}}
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
# hero: every layer runs on underneath all the later ones
b=""; X=[70,200,330,460]; Y=[440,376,312,248]
mix=[[(140,475,55,18,GR),(280,472,65,20,RD),(420,475,55,20,SL)],[(265,408,55,20,BL),(400,410,60,20,HE),(575,408,60,20,GR)],[(400,344,60,20,RD),(530,346,50,18,BL),(690,344,70,20,HE)],[(660,282,60,18,GR),(770,280,45,18,BL),(860,282,40,18,RD)]]
for i in range(4): b+=slab(X[i],Y[i],450,64,STONE[3-i],mix[i])
b+=f'<rect x="484" y="248" width="12" height="256" fill="{LF}" opacity=".75"/>'+flame(490,248)
b+=f'<path d="M556 374c-8 -40 4 -92 22 -136c14 34 30 90 20 136z" fill="{ICE}" opacity=".9"/>'
b+=f'<path d="M512 440c-6 -70 2 -160 14 -212c14 52 20 142 16 212z" fill="#a9b8c4" opacity=".9"/>'
for x in (640,668,842): b+=house(x,248)
b+=man(745,248)
b+=reach(590,110,74,32,SL)+reach(735,70,86,34,EM,.75)+reach(872,120,74,32,HE)
b+=t(590,115,"The Sleet",17)+t(735,68,"The Empire’s Reach",16)+t(735,86,"its god is waking",14)+t(872,125,"The Hessane’s",16)
for i,(n) in enumerate(["Older still","Older","The last age"]): b+=t(X[i]+10,Y[i]-10,n,16,"start")
b+=t(420,206,"The Tread",20,"end",w=700)+t(420,224,"our age, now",15,"end")+'<path d="M428 214H466V242" fill="none" stroke="#e9dfcd" stroke-width="1.4"/>'
b+=t(794,350,"A Reach that lasted",15,"start",ICE)+f'<path d="M788 345H600" stroke="{ICE}" stroke-width="1.2"/>'
b+=t(794,415,"Another, older one",15,"start","#a9b8c4")+'<path d="M788 410H548" stroke="#a9b8c4" stroke-width="1.2"/>'
b+=t(664,480,"Fire, too old to melt",15,"start")+'<path d="M656 475H498" stroke="#e9dfcd" stroke-width="1.2"/>'
b+='<path d="M70 535H900" stroke="#e9dfcd" stroke-width="2" marker-end="url(#ar)"/>'+t(485,560,"later",16)
b+='<path d="M34 504V130" stroke="#e9dfcd" stroke-width="2" marker-end="url(#ar)"/>'+t(48,140,"made from what’s below",16,"start")
hero=svg(960,575,b,"A staircase drawn from the side. Each age is an equal layer, set forward and on top of the one before. Our age, the Tread, is the top layer, with living Reaches floating beside it.","wide")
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
P=[("While an age lasts","Each people’s Reach lies beside the Tread, behind its own barrier."),("Near the end","The strongest people’s god wakes and pulls the other Reaches in."),("The melt","The barriers fail. The Reaches run together and draw the substance out of the old world."),("The setting","The mixture sets as new ground: a new Tread. What’s left of the old age lies beneath it.")]
story="".join(f'<li>{panel(i+1)}<h3>{h}</h3><p>{p}</p></li>' for i,(h,p) in enumerate(P))
b='<rect width="420" height="230" fill="#211c19"/>'
b+='<path d="M210 38A74 74 0 1 1 138 94" fill="none" stroke="#e9dfcd" stroke-width="3" marker-end="url(#ar)"/>'+t(210,118,"the same ages",16)+t(210,138,"come round again",16)
wheel=svg(420,230,b,"A circle that returns to its start")
b='<rect width="420" height="230" fill="#211c19"/>'
for i,c in enumerate([GR,SL,RD,LF]): b+=slab(50+50*i,170-38*i,210,38,STONE[3-i],[(50+50*i+60,190-38*i,42,13,c)])
b+='<path d="M50 118L170 28" stroke="#e9dfcd" stroke-width="3" marker-end="url(#ar)"/>'
stair=svg(420,230,b,"A staircase where every step has a new colour")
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
# the gap: equal, overlapping steps, with the dropped one fallen out of the stair
DR="#7d5a78"
b='<rect width="960" height="560" fill="#211c19"/>'; GX=[60,170,390,500]; GY=[384,320,192,128]; GN=["An early age","The giants’ age","The last age","The Tread"]
gm=[[(150,418,55,18,GR),(300,418,60,20,RD)],[(250,353,30,14,HE),(520,353,40,14,BL)],[(560,226,60,20,GR),(760,226,55,18,RD)],[(650,162,55,18,BL),(850,162,55,18,HE)]]
for i in range(4): b+=slab(GX[i],GY[i],430,64,STONE[3-i],gm[i])
b+='<rect x="280" y="256" width="430" height="64" fill="none" stroke="#d98a72" stroke-width="2" stroke-dasharray="8 7"/>'+t(495,294,"the gap",18,c="#d98a72")
b+=f'<g transform="rotate(9 700 460)"><path d="M480 430H910L880 448L900 464L876 494H510L488 464L506 450z" fill="{DR}"/><path d="M480 430H910" stroke="#a98aa5" stroke-width="4"/><g fill="#3a2338" opacity=".4"><ellipse cx="575" cy="464" rx="55" ry="18"/><ellipse cx="800" cy="462" rx="60" ry="17"/></g></g>'
b+='<path d="M722 292C790 306 806 340 800 404" fill="none" stroke="#d98a72" stroke-width="2.4" stroke-dasharray="6 6" marker-end="url(#ar)"/>'
for i in (0,1,2): b+=t(GX[i]+10,GY[i]-10,GN[i],16,"start")
b+=t(510,118,"The Tread",20,"start",w=700)+house(690,128)+house(850,128)+man(770,128)
b+='<path d="M400 312V268M440 312V268" stroke="#e9dfcd" stroke-width="2.4" marker-end="url(#ar)"/>'+t(268,274,"drained twice",15,"end")
b+=t(690,470,"The world that fell",18,w=700)+t(690,540,"the Drop: everything outside the stair",16,c="#c9a5c4")
gap=svg(960,560,b,"Four equal steps of a stair, with a gap where a fifth should be, between the giants’ age and the last age. The world that was there has torn loose and is falling through the Drop, outside the stair.","wide")
# the Long Wake stays put, a shaft beside the steps; the rope is the tie from it to the world that fell
RP="#c98a9a"
b='<rect width="960" height="700" fill="#211c19"/>'
b+=slab(40,308,400,64,STONE[2],[(120,342,50,18,HE),(330,342,55,18,BL)])+slab(260,180,400,64,STONE[1],[(340,214,50,18,GR),(600,214,50,18,RD)])+slab(370,116,400,64,STONE[0],[(430,150,45,18,BL),(690,150,55,18,HE)])
b+='<rect x="150" y="244" width="400" height="64" fill="none" stroke="#d98a72" stroke-width="2" stroke-dasharray="8 7"/>'+t(250,282,"the gap",18,c="#d98a72")
b+=t(50,298,"The giants’ age",16,"start")+t(268,170,"The last age",16,"start")+t(378,104,"The Tread",20,"start",w=700)
b+=f'<rect x="486" y="116" width="48" height="154" fill="{ICE}" opacity=".88"/>'
for x in (474,510): b+=f'<path d="M{x-14} 116q18 -28 38 0z" fill="#59664f"/><rect x="{x+1}" y="104" width="8" height="12" fill="#211c19"/>'
b+=man(560,116,"#c9bda4",1.05)+man(592,116,"#c9bda4",1.05)  # husks, up and out of the barrows
b+='<path d="M498 146V124M522 146V124" stroke="#5b7486" stroke-width="2.4" stroke-dasharray="4 4"/>'
for y in (170,192):
    for x in (498,510,522): b+=man(x,y,"#3a332e",.85)
b+='<path d="M494 232V218l5 -9l5 9v-8l6 -13l6 13v6l5 -10l5 10v16z" fill="#8d7ba6"/>'  # the elves' evening city
b+='<path d="M496 268V238h28V268z" fill="#3a332e"/>'+man(510,263,LF,1.0)+f'<path d="M480 270H540" stroke="{LF}" stroke-width="3"/>'
for k,(o,w1) in enumerate([(-12,3.4),(0,3.8),(12,3.4)]):
    b+=f'<path d="M{510+o} 272C{510-o*1.2} 340 {510+o*.9} 400 {510-o*.12} 462S{510+o*.9} 540 {510-o} 590" fill="none" stroke="{RP}" stroke-width="{w1}"/>'
b+=f'<g transform="rotate(6 540 620)"><path d="M340 588H740L716 606L734 622L712 652H366L346 624L362 608z" fill="{DR}"/><path d="M340 588H740" stroke="#a98aa5" stroke-width="4"/><g fill="#3a2338" opacity=".4"><ellipse cx="430" cy="622" rx="50" ry="17"/><ellipse cx="650" cy="620" rx="55" ry="16"/></g></g>'
b+=t(540,630,"The world that fell",18,w=700)+'<path d="M790 570V650" stroke="#a98aa5" stroke-width="2.4" marker-end="url(#ar)"/>'+t(806,604,"still falling,",15,"start",c="#c9a5c4")+t(806,624,"through the Drop",15,"start",c="#c9a5c4")
def lead(y,x1,lines,c="#e9dfcd"):
    return f'<path d="M{x1} {y}H784" stroke="{c}" stroke-width="1.2"/>'+"".join(t(792,y+5+19*i,l,15,"start",c) for i,l in enumerate(lines))
b+=lead(88,606,["husks: old bones,","nobody inside"])+lead(136,538,["the Long Wake, a shaft.","It stays where it is"],ICE)
b+=lead(184,538,["human trenches, and the","Watch, souls still inside"])+lead(228,538,["the elves’ evening city"],"#b9a6d6")+lead(272,544,["the commander, on the","throne they left behind"],LF)+lead(380,524,["the rope: the fallen","people’s tie to it.","Only this stretches"],RP)
b+=t(470,430,"a few things climb",15,"end",c="#c9a5c4")+'<path d="M482 462V402" stroke="#a98aa5" stroke-width="2.4" marker-end="url(#ar)"/>'
rope=svg(960,700,b,"The Long Wake is a shaft standing beside the Tread and the last age, down to the edge of the gap. Husks rise from the barrows at its top. Inside it the Watch stands in ranks, above the elves’ evening city, with the commander on the throne at the broken edge below. From there a thin rope of blood runs down to the world that fell, which is still falling through the Drop.","wide")
# the climax: where the fallen world lands, and where the stair breaks
def stack(ox,ys):
    o=""
    for i,(dx,y,n) in enumerate(ys): o+=slab(ox+dx,y,270,40,[STONE[3],STONE[1],STONE[0]][i])+t(ox+dx+135,y+26,n,15,w=700 if i==2 else 400)
    return o
def fallen(x,y): return f'<path d="M{x} {y}H{x+270}L{x+254} {y+12}L{x+266} {y+24}L{x+250} {y+44}H{x+16}L{x+4} {y+26}L{x+14} {y+13}z" fill="{DR}"/><path d="M{x} {y}H{x+270}" stroke="#a98aa5" stroke-width="4"/>'+t(x+135,y+28,"the world that fell",15,w=700)
b='<rect width="960" height="480" fill="#211c19"/><path d="M480 30V450" stroke="#4c453f" stroke-width="1.5"/>'
b+=t(240,44,"1. The rope springs back",18,w=700)+t(720,44,"2. The stair breaks at the gap",18,w=700)
b+=stack(40,[(0,300,"the giants’ age"),(60,220,"the last age"),(90,180,"The Tread")])+fallen(160,132)
b+='<rect x="70" y="260" width="270" height="40" fill="none" stroke="#d98a72" stroke-width="2" stroke-dasharray="8 7"/>'+t(205,285,"the gap",16,c="#d98a72")
b+=f'<path d="M330 420C440 400 474 300 440 160" fill="none" stroke="{RP}" stroke-width="3.6" marker-end="url(#ar)"/>'+t(320,425,"up out of the Drop",15,"end",c="#c9a5c4")
b+=t(240,112,"it lands on top of our age",15)
b+='<g transform="rotate(13 700 210)">'+slab(600,200,270,40,STONE[1])+t(735,226,"the last age",15)+slab(616,160,270,40,STONE[0])+t(751,186,"The Tread",15,w=700)+fallen(632,112)+'</g>'
b+='<g transform="rotate(-9 640 370)">'+slab(520,350,270,40,STONE[3])+t(655,376,"the giants’ age",15)+'</g>'
b+=t(655,312,"it gives way here",16,c="#d98a72")
b+='<path d="M890 300V400M560 400V445M720 385V445" stroke="#e9dfcd" stroke-width="2.4" marker-end="url(#ar)"/>'+t(640,440,"all of it, into the Drop",15,c="#c9a5c4")
climax=svg(960,480,b,"Two pictures. First, the fallen world is pulled up out of the Drop by the rope and lands on top of the Tread, with the gap still open under the last age. Then its weight breaks the stair at the gap, and every step falls.","wide")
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
# who wants what: each side's aim and where it leads
b='<rect width="960" height="470" fill="#211c19"/>'
def box(x,y,w,h,c,head,lines):
    o=f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="#2d2622" stroke="{c}" stroke-width="2"/>'+t(x+w/2,y+28,head,18,w=700)
    return o+"".join(t(x+w/2,y+52+20*i,l,15) for i,l in enumerate(lines))
b+=box(30,30,270,96,EM,"The heads of the Empire",["use the throne to hold this age still:","ordered, human, for ever"])
b+=box(660,30,270,96,LF,"The hero",["a soldier, who can choose a side","or stop both"])
b+=box(345,30,270,96,DR,"The fallen’s great powers",["land on top of our world, whatever it","breaks. Most of their people don’t know"])
b+=box(345,176,270,88,ICE,"The commander’s throne",["whoever holds it can stop the way up,","or hold an age still"])
b+=f'<path d="M165 130L338 200" stroke="{EM}" stroke-width="2.4" marker-end="url(#ar)"/><path d="M480 130V170" stroke="{DR}" stroke-width="2.4" marker-end="url(#ar)"/><path d="M795 130L622 200" stroke="{LF}" stroke-width="2.4" marker-end="url(#ar)"/>'
E4=[(20,EM,"1. The Empire wins",["Our world is held still for","ever, with no magic and","no one else in it."]),(255,EM,"2. The melt runs wild",["Our world dies now, and","nearly everyone with it.","Strangers get a new age."]),(490,DR,"3. The fallen land",["Their world is on top.","Then the whole stair falls,","every age with it."]),(725,LF,"4. Both are stopped",["Our world lives, and ends some","day in its own time. The hero","chooses who keeps the throne."])]
for x,c,h,l in E4: b+=box(x,320,215,120,c,h,l)
b+=f'<path d="M430 268L150 314" stroke="{EM}" stroke-width="2" marker-end="url(#ar)"/><path d="M460 268L372 314" stroke="{EM}" stroke-width="2" marker-end="url(#ar)"/><path d="M505 268L590 314" stroke="{DR}" stroke-width="2" marker-end="url(#ar)"/><path d="M535 268L815 314" stroke="{LF}" stroke-width="2" marker-end="url(#ar)"/>'
wants=svg(960,470,b,"The Empire, the powers of the fallen world and the hero all come to the commander’s throne. Four endings follow: our world is held still for ever, it dies in a melt, the fallen land on it and the whole stair falls, or it lives.","wide")
head=HEAD.replace("{{","{").replace("}}","}")
import re
head=re.sub(r'content="An illustrated.*?"','content="An illustrated explainer of a fantasy world\'s cosmology in stone and ember colours. Diagrams show ages as steps of a staircase, a four-panel storyboard of realms melting into a new world, and how a person crosses between ages. Ends with weak spots and open questions. Also: worldbuilding storyboard, magic system diagram."',head)
html=head+f'''</head><body>
<header><h1>Each age is made from the last</h1><p><span>Every step is a real place that still exists, living or dead. You can travel to an older one, but you can’t go back in time.</span></p><div class="scroll">{hero}</div><p><span>Every age is the same size, and each one covers the whole world. They’re drawn fanned out, like cards, so you can see them all.</span></p></header>
<section><h2>How Reaches become the next step</h2><ol class="story">{story}</ol><p><span>A Reach is one people’s picture of the world. When every picture runs together, what’s left is one picture that everybody shares, and a picture everybody shares is what “real” means here.</span></p></section>
<section><h2>One age’s magic is the next age’s nature</h2><p><span>Whatever melts in becomes part of how the new world works. Shamans can still draw on it there. These are examples, not decisions.</span></p><dl><div><dt>A people of cold and forgetting</dt><dd>In the next age: winter, and the way old people lose names.</dd></div><div><dt>A people who counted the stars</dt><dd>In the next age: tides and seasons that keep time.</dd></div><div><dt>Our Empire of roads and orders</dt><dd>In the next age: perhaps rivers that run perfectly straight.</dd></div></dl></section>
<section><h2>Why it isn’t a wheel</h2><div class="two"><figure>{wheel}<figcaption>A wheel comes back to where it began.</figcaption></figure><figure>{stair}<figcaption>A stair repeats the way steps are made, but each is made of different peoples, so no age ever returns.</figcaption></figure></div></section>
<section><h2>Crossing to an older age</h2><div class="scroll">{cross}</div><p><span>You cross where the layers wear thin, or along a Reach that runs through both ages. You stay in the same spot. It’s what remains of that age, not the past itself, so its history can’t be changed. The well may be the same, the hill a mountain, and the river gone.</span></p></section>
<section><h2>The two maps don’t line up</h2><div class="scroll">{maps}</div><dl class="pair"><div><dt>A lost region</dt><dd>It’s in the old age and not in ours. With nothing above it, there’s no way home from here: you walk back to where the maps overlap.</dd></div><div><dt>A new region</dt><dd>It’s in our age and matches nothing in any other. With nothing below it, there are no barrows and no old magic.</dd></div></dl></section>
<section><h2>The gap in the stair</h2><div class="scroll">{gap}</div><p><span>One step was finished, and beautiful. Its people refused to let their world end, and it tore loose. Nobody planned what came next: the giants’ step was drawn on a second time, and the last age set across the hole like a floor over a pit. The gap is the hole, the Drop is what’s outside it, and the world that fell is still falling there.</span></p></section>
<section><h2>The shaft and the rope</h2><div class="scroll">{rope}</div><p><span>The Long Wake is a Reach, made by a people who refused to die. Inside, it’s layered like a tell, a mound where each people built on the last: human trenches over the elves’ city. It stays where it is. Their world is what fell, and they’re still tied by blood to what they made: that tie is the rope. A few things can climb it, and the Watch stands in their way. A whole world can’t, unless a melt drops every barrier.</span></p></section>
<section><h2>If the fallen win</h2><div class="scroll">{climax}</div><p><span>The farther they fall, the tighter the rope is drawn, and only the barriers hold it back. When a melt drops them, it pulls once. Their world lands on top of ours, before a new age can set. An ordinary step is made from the one below, so it adds no weight. This one brings all of its own, and the last age is only a floor over a pit. This is suggested, not decided.</span></p></section>
<section><h2>When each people was born, and when it stood highest</h2><div class="scroll">{peoples}</div><p><span>The thick part is a people’s height. The thin part is the rest of its life.</span></p></section>
<section><h2>Who wants what</h2><div class="scroll">{wants}</div><p><span>The Empire is the first people to build a god on purpose. These endings are a direction, not a decision.</span></p></section>
<section><h2>Is this a Reach or an older age?</h2><dl class="pair"><div><dt>An older age: “I know this place”</dt><dd>Nearly the same hills and rivers, some the wrong size and some missing, under someone else’s ruins. A whole world, with weather, distance and decay.</dd></div><div><dt>A Reach: “This isn’t a place”</dt><dd>One people’s obsession, made solid. No map matches it, and one idea rules everything: only cold, only stone, only fire.</dd></div></dl></section>
<section><h2>What happens to a Reach’s magic</h2><dl><div><dt>Most of it melts in</dt><dd>It becomes nature in the next age, and shamans can still draw on it. If the next age has a Reach of cold, its own people made it.</dd></div><div><dt>Some of it is held</dt><dd>A Reach that someone refuses to let melt keeps its power, and runs up beside every later age, like a shaft beside the floors of a building.</dd></div><div><dt>A little is too old</dt><dd>Fire, healing and Death are so ancient that no god can touch them. They carry on unchanged.</dd></div></dl></section>
<section><h2>What this explains</h2><dl><div><dt>The barrows</dt><dd>The graves of a people who kept watch. The song kept them quiet. Since it was banned, the bones get up with nobody inside.</dd></div><div><dt>Fire</dt><dd>Fire is older than the gods who end ages, so every age has the same fire in it.</dd></div><div><dt>The Empire’s waking god</dt><dd>Built on purpose, to make this age the last. The fallen tried something like it, and their world tore loose.</dd></div></dl></section>
<section><h2>Weak spots and open questions</h2><ul><li>Why do the hills and rivers half survive a melt when so much else changes? Suggested: the land is the slowest thing to forget its shape.</li><li>How do people survive the melt? Suggested: a few shelter in a Reach that lasts.</li><li>What was the first step made from, when there was nothing below it?</li><li>If fire, healing and Death are too old for any god to swallow, can the Empire ever leave a world with no magic in it?</li><li>If the rope snaps, what happens to both ends?</li></ul></section></body></html>'''
open(sys.argv[1],"w",encoding="utf-8").write(html)
