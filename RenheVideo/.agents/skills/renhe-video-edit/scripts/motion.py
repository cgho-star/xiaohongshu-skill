"""Animated ASS overlays and non-musical Foley transients."""
import array, math, random, sys, wave
import re, unicodedata

def width(t):
    return sum(1 if unicodedata.east_asian_width(c) in "WF" else .58 for c in t if c!="*")

def safe(t):
    if not isinstance(t,str) or any(c in t for c in "{}\\\n\r"):
        raise ValueError("文字中含换行或 ASS 控制符，请分行或删除")
    return t

def graphics(path,font,style,title,captions,events,total,stamp):
    if not re.fullmatch(r"[\w .\-]+",font):
        raise ValueError("请填写字体家族名")
    gold="52D9FF"
    accent={"ai":"D3F865","explain":"60DFFF","field":gold,"budget":"FFAD78","legacy":"FFCC70"}[style]
    rows=["[Script Info]","ScriptType: v4.00+","PlayResX: 1080","PlayResY: 1920","WrapStyle: 2","ScaledBorderAndShadow: yes",
          "[V4+ Styles]","Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
          f"Style: Main,{font},68,&H00FFFFFF,&H00FFFFFF,&H00170F09,&H66000000,-1,0,0,0,100,100,0,0,1,5,2,5,0,0,0,1",
          "[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    def add(t,z,cmd,text,layer=4):
        z=min(total,z)
        if z>t:
            rows.append(f"Dialogue: {layer},{stamp(t,True)},{stamp(z,True)},Main,,0,0,0,,{{{cmd}}}{text}")
    def rect(t,z,x,y,w,h,color,grow=False,alpha="10"):
        anim=r"\fscx0\t(0,330,\fscx100)" if grow else ""
        add(t,z,fr"\an7\pos({x},{y})\p1\bord0\shad0\c&H{color}&\alpha&H{alpha}&\fad(90,100)"+anim,
            f"m 0 0 l {w} 0 {w} {h} 0 {h} 0 0",1)
    def label(t,z,text,y,size,col="FFFFFF",kind="pop",x=507,span=850):
        text=safe(text)
        size=min(size,int(span/max(width(text),1)))
        if size<37:
            raise ValueError("字太多，请拆句 "+text)
        cmd=fr"\pos({x},{y})\fs{size}\c&H{col}&\fad(55,80)"
        if kind=="pop":
            cmd+=r"\fscx82\fscy82\t(0,130,\fscx104\fscy104)\t(130,230,\fscx100\fscy100)"
        if kind=="slide":
            cmd=fr"\move({x-70},{y},{x},{y},0,200)\fs{size}\c&H{col}&\fad(120,80)"
        if kind=="type":
            text="".join(fr"{{\alpha&HFF&\t({i*52},{i*52+40},\alpha&H00&)}}{c}" for i,c in enumerate(text))
        add(t,z,cmd,text)
    if title:
        end=total if style=="legacy" else min(3.2,total)
        if style=="legacy":
            rect(0,end,0,0,1080,390,"9F5511")
            rect(0,end,0,1660,1080,260,"9F5511")
        lines=title.split("|")
        if len(lines)>2:
            raise ValueError("标题最多两行")
        for i,line in enumerate(lines):
            label(.12*i,end,line,256+112*i,93,accent if i else "FFFFFF","pop")
        rect(.14,end,335,322+112*(len(lines)-1),342,9,accent,True)
    for t,z,text in captions:
        safe(text)
        if width(text)>25:
            raise ValueError("请拆分长字幕 "+text)
        text=re.sub(r"\*([^*]+)\*",lambda m:fr"{{\c&H{accent}&}}"+m[1]+r"{\c&HFFFFFF&}",text)
        text=text.replace("*","")
        plain=re.sub(r"\{.*?\}","",text)
        if width(plain)>13:
            target=math.ceil(len(plain)/2)
            tokens=re.findall(r"\{[^}]+\}|.",text)
            n=0
            for i,c in enumerate(tokens):
                n+=int(not c.startswith("{"))
                if n==target:
                    tokens.insert(i+1,r"\N")
                    break
            text="".join(tokens)
        add(t,z,r"\pos(510,1460)\fs62\fad(35,42)",text,5)
    for e in events:
        t=e["at"]
        z=min(total,t+e.get("duration",1.65))
        kind=e["kind"]
        text=e.get("text","")
        if z<=t:
            raise ValueError("动效时长无效")
        if kind in ["slide","pop","type","cta"]:
            if kind=="cta":
                rect(t,z,132,1110,750,142,accent,True)
                add(t,z,r"\pos(507,1181)\c&H22150C&\bord0\shad0\fs66\fad(160,90)",safe(text))
                if width(text)>10:
                    raise ValueError("CTA 请缩至十字")
            else:
                label(t,z,text,1175,79,accent,kind)
                rect(t,z,284,1240,446,8,accent,True)
        elif kind in ["chart","steps"]:
            items=e["items"]
            if not 1<=len(items)<=3 or z-t<.5*len(items):
                raise ValueError("请给图解留出阅读时间，最多三项")
            rect(t,z,67,856,875,465,"24180E",False,"12")
            label(t,z,text,930,57,accent,"slide")
            if kind=="chart":
                values=[float(v[1]) for v in items]
                if min(values)<0 or max(values)<=0:
                    raise ValueError("图表需使用非负数")
            for i,item in enumerate(items):
                a=t+.18+i*.34
                y=1020+i*99
                if kind=="steps":
                    label(a,z,f"{i+1:02}   "+safe(item),y,58,"FFFFFF","slide")
                else:
                    label(a,z,item[0],y,45,"FFFFFF","slide",209,216)
                    rect(a,z,332,y-15,round(326*values[i]/max(values)),30,accent if not i else gold,True)
                    label(a,z,str(item[1]),y,45,"FFFFFF","pop",793,205)
        else:
            raise ValueError("未知动效 "+kind)
    path.write_text("\n".join(rows)+"\n",encoding="utf-8-sig")

def effects(path,events,total):
    rate=48000
    out=array.array("h",[0])*round(total*rate)
    defaults={"slide":"swish","type":"click","pop":"tap","chart":"page","steps":"page","cta":"click"}
    rng=random.Random(927)
    used=False
    for event in events:
        name=event.get("sound",defaults[event["kind"]])
        if name=="none":
            continue
        if name not in ("click","tap","swish","page"):
            raise ValueError("未知音效 "+name)
        start=round(event["at"]*rate)
        size=int(rate*dict(click=.042,tap=.085,swish=.29,page=.22)[name])
        low=0
        for j in range(min(size,len(out)-start)):
            f=j/size
            noise=rng.uniform(-1,1)
            low+=dict(click=.85,tap=.11,swish=.09,page=.42)[name]*(noise-low)
            if name=="swish":
                amp=.21*math.sin(math.pi*f)**2
            elif name=="page":
                amp=.13*math.sin(math.pi*f)*rng.random()
            else:
                amp=(.13 if name=="click" else .27)*math.exp(-7*f)
            out[start+j]=max(-10000,min(10000,out[start+j]+int(32767*low*amp)))
        used=True
    if used:
        if sys.byteorder!="little":
            out.byteswap()
        with wave.open(str(path),"wb") as f:
            f.setparams((1,2,rate,0,"NONE",""))
            f.writeframes(out.tobytes())
    return used
