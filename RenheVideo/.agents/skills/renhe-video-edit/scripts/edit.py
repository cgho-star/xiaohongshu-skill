"""Local vertical edit engine. No network or Python packages required."""
from pathlib import Path
import argparse, datetime as dt, json, math, os, platform, re, shutil, subprocess, sys, tempfile, zipfile
from functools import lru_cache
from fractions import Fraction
from motion import graphics, effects

HOME = Path.home()
BASE = Path(__file__).resolve().parents[1]
CACHE = Path(os.environ.get("RH_HOME", (BASE.parents[2]/"local" if (BASE.parents[2]/"selftest.py").exists() else HOME/"RenheMedia"))).expanduser().resolve()
APP = HOME / "AppData/Local/AIYOUMOVIE/App/resources/Speech"
MODEL = HOME / "AppData/Roaming/AIYOUMOVIE/Components/Speech/ggml-base-q5_1.bin"

def require(ok, message):
    if not ok:
        raise ValueError(message)

def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))

def save(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf8")

def executable(name):
    exe = name + (".exe" if os.name == "nt" else "")
    for folder in (CACHE/"bin", HOME/"Tools/ffmpeg", APP):
        p = folder/exe
        if p.is_file():
            return str(p)
    return shutil.which(name)

def call(*args, cwd=None):
    p = subprocess.run([str(a) for a in args], capture_output=True, cwd=cwd)
    log = p.stderr.decode("utf8","replace")
    if p.returncode:
        raise RuntimeError(log[-1800:] or "命令失败 "+str(args[0]))
    return p.stdout.decode("utf8","replace"), log

def ff(*args, cwd=None, verbose=False):
    return call(executable("ffmpeg"), "-nostdin","-hide_banner","-nostats","-v",
                "info" if verbose else "error","-xerror","-filter_complex_threads","3",*args,cwd=cwd)

@lru_cache(maxsize=512)
def probe(p):
    require(p.is_file(), f"缺少素材 {p}")
    info = json.loads(call(executable("ffprobe"),"-v","error","-show_streams","-show_format","-of","json",p)[0])
    def stream(t):
        return next((s for s in info["streams"] if s["codec_type"]==t and not s.get("disposition",{}).get("attached_pic")), {})
    v,a=stream("video"),stream("audio")
    d=float(info["format"].get("duration",v.get("duration",a.get("duration",0))))
    return v,a,d

def voice_model():
    return next((p for p in [CACHE/"models/whisper.bin",MODEL] if p.is_file()),None)

def doctor():
    for folder in ["bin","models","music","projects","fonts","skills"]:
        (CACHE/folder).mkdir(exist_ok=True,parents=True)
    catalog=CACHE/"music/tracks.json"
    if not catalog.exists():
        save(catalog,[])
    print("本地工作区",CACHE)
    for name in ["ffmpeg","ffprobe","whisper-cli"]:
        print(name,executable(name) or "未找到")
    print("可选中文转写模型",voice_model() or "无，可导入 SRT")
    roots=[CACHE/"skills",HOME/".agents/skills",HOME/".codex/skills",
           BASE.parents[3]/"VideoSkills/.agents/skills",BASE.parent]
    for name in ("autoclip","video-editing-skill","herk-edit-kit","cut-silences","cut-mistakes","edit-video","gsap","hyperframes","hyperframes-cli","hyperframes-registry","template-cloner"):
        path=next((r/name for r in roots if (r/name/"SKILL.md").exists()),None)
        if path:
            print("可选本地技能",name,path)
    require(executable("ffmpeg") and executable("ffprobe"),"需要 FFmpeg 与 ffprobe，参见使用说明")
    filters=ff("-filters")[0]
    for name in ("ass","ebur128","atempo","blackdetect","freezedetect","alimiter","hqdn3d"):
        require(re.search(r"\s"+name+r"\s",filters),f"FFmpeg 缺少 {name}")
    require("libx264" in ff("-encoders")[0], "需要带 libx264 的 FFmpeg")
    print("剪辑内核就绪。请在试片中确认中文字体。")

def scan(folder, out):
    rows=[]
    for p in sorted(folder.rglob("*")):
        if p.suffix.lower() not in {".mp4",".mov",".mkv",".m4v",".avi",".webm",".wav",".m4a"} or not p.is_file():
            continue
        try:
            v,a,d=probe(p)
            rows.append(dict(file=str(p),duration=d,width=v.get("width"),height=v.get("height"),
                             fps=v.get("avg_frame_rate"),audio=a.get("codec_name"),role="待标注"))
        except Exception as ex:
            rows.append(dict(file=str(p),error=str(ex)))
    require(not out.exists(),"清单已存在，请换文件名")
    save(out,rows)
    print(out,len(rows))

def stamp(t,ass=False):
    n=round(t*(100 if ass else 1000))
    sec,frac=divmod(n,100 if ass else 1000)
    h,r=divmod(sec,3600)
    m,s=divmod(r,60)
    return f"{h}:{m:02}:{s:02}.{frac:02}" if ass else f"{h:02}:{m:02}:{s:02},{frac:03}"

def subtitles(p):
    text=p.read_text(encoding="utf-8-sig")
    def secs(s):
        h,m,v=s.replace(",",".").split(":")
        return int(h)*3600+int(m)*60+float(v)
    rows=[]
    for b in re.split(r"\n\s*\n",text.strip()):
        lines=b.strip().splitlines()
        if lines and lines[0].isdigit():
            lines=lines[1:]
        require(len(lines)>=2 and "-->" in lines[0],"SRT 格式错误")
        a,z=map(secs,lines[0].split("-->"))
        require(0<=a<z and (not rows or a>=rows[-1][1]-.001),"字幕倒序或重叠")
        rows.append([a,z,"".join(lines[1:])])
    return rows

def prepare(src, out, srt, transcribe):
    v,a,d=probe(src)
    require(v and a,"口播需要画面和声音")
    out.mkdir(parents=True,exist_ok=False)
    if transcribe:
        require(not srt and voice_model() and executable("whisper-cli"),"转写需要本地 whisper-cli 和模型，或直接提供 --srt")
        wav=out/"speech.wav"
        ff("-i",src,"-vn","-ac","1","-ar","16000",wav)
        call(executable("whisper-cli"),"-m",voice_model(),"-l","zh","-osrt","-of",out/"speech","-f",wav)
        srt=out/"speech.srt"
    cues=subtitles(srt) if srt else []
    _,log=ff("-i",src,"-vn","-af","silencedetect=n=-36dB:d=0.45","-f","null","-",verbose=True)
    gaps=[[round(float(x)+.12,3),round(float(y)-.15,3)] for x,y in re.findall(r"silence_start: ([\d.]+).*?silence_end: ([\d.]+)",log,re.S)]
    duplicates=[i+1 for i in range(1,len(cues)) if cues[i][2]==cues[i-1][2]]
    save(out/"review.json",dict(candidate_silences=gaps,repeated_lines=duplicates,applied=False))
    save(out/"plan.json",dict(speed=1.15,style="field",title="",shots=[dict(file=str(src),start=0,end=round(d,3),subs=cues)],events=[]))
    print(out/"plan.json","先审核静音、重录与字幕，再编辑镜头。")

def check(file, n=None):
    v,a,d=probe(file)
    require((v.get("width"),v.get("height"),v.get("codec_name"),a.get("codec_name"),a.get("sample_rate"))==
            (1080,1920,"h264","aac","48000"),"导出规格不符")
    require(Fraction(v["avg_frame_rate"])==30 and Fraction(v["r_frame_rate"])==30,"帧率错误")
    if n is not None:
        require(int(v["nb_frames"])==n,"帧数与计划不一致")
    skew=abs(float(v["duration"])-float(a["duration"]))
    require(skew<.034,"音轨与画面时长差超过一帧")
    _,log=ff("-threads","3","-i",file,"-vf","scale=144:256,blackdetect=d=0.1,freezedetect=n=-52dB:d=0.65",
             "-af","ebur128=peak=true:framelog=verbose","-f","null","-",verbose=True)
    tail=log.split("Summary:")[-1]
    loud=re.search(r"I:\s+([-\d.]+) LUFS",tail)
    peak=re.search(r"Peak:\s+([-\d.]+) dBFS",tail)
    issues=[x.split("]")[-1].strip() for x in log.splitlines() if "black_start:" in x or "freeze_start:" in x]
    if not loud or float(loud[1]) < -24 or float(loud[1]) > -11:
        issues.append("复听响度")
    if not peak or float(peak[1])> -1:
        issues.append("复听峰值或静音")
    return dict(file=file.name,seconds=d,frames=v["nb_frames"],av_delta=round(skew,5),
                LUFS=loud[1] if loud else None,true_peak=peak[1] if peak else None,review=issues)

def music(catalog, platform_name):
    today=dt.date.today()
    history=CACHE/"music/history.json"
    recent=(load(history) if history.exists() else [])[-5:]
    picks=[]
    for item in load(catalog):
        if platform_name not in item["platforms"] or item["id"] in recent:
            continue
        age=(today-dt.date.fromisoformat(item["checked"])).days
        if not (0<=age<=7 and item.get("source") and item.get("scope") and item.get("supplied") is True):
            continue
        if item.get("expires") and dt.date.fromisoformat(item["expires"])<today:
            continue
        if (catalog.parent/item["file"]).is_file():
            picks.append((age,int(item["rank"]),item["id"]))
    print(sorted(picks) or "无近期可用候选，更新榜单记录和已提供的音频，先交无配乐版")
    return sorted(picks)


def render(plan_path, out):
    cfg=load(plan_path)
    base=plan_path.parent
    speed=float(cfg.get("speed",1.15))
    require(.75<=speed<=1.5,"总速度范围 0.75–1.5")
    require(cfg.get("shots"),"没有镜头")
    style=cfg.get("style","field")
    require(style in ("field","explain","budget","ai","legacy"),"风格名称错误")
    require(style!="legacy" or cfg.get("legacy_requested") is True,"旧版须明确选用")
    out.mkdir(exist_ok=False,parents=True)
    save(out/"decisions.json",cfg)
    inputs=[]
    graph=[]
    parts=[]
    captions=[]
    events=[]
    timeline=[]
    frames=0
    def add(path, start=None, length=None):
        idx=sum(a=="-i" for a in inputs)
        inputs.extend(["-threads","2"])
        if start is not None:
            inputs.extend(["-ss",str(start),"-t",str(length)])
        inputs.extend(["-i",str(path)])
        return idx
    for j,shot in enumerate(cfg["shots"]):
        src=(base/shot["file"]).resolve()
        v,a,d=probe(src)
        x,y=float(shot["start"]),float(shot["end"])
        rate=float(shot.get("rate",1))*speed
        require(a and 0<=x<y<=d+.012 and .5<=rate<=2, f"镜头 {j+1} 时段、音轨或速度无效")
        count=round((y-x)*30/rate)
        require(count>=3,"镜头太短")
        offset=frames/30
        length=count/30
        b=shot.get("broll")
        i=add(src,x,y-x)
        k=i
        vspeed=rate
        if b:
            cover=(base/b["file"]).resolve()
            bv,_,bd=probe(cover)
            at=float(b.get("start",0))
            span=(y-x) if b.get("sync") else length
            require(bv and 0<=at and at+span<=bd+.01,"辅助画面长度不足")
            k=add(cover,at,span)
            vspeed=rate if b.get("sync") else 1
        else:
            require(v,"纯音频必须配辅助画面")
        zoom=float(shot.get("zoom",1))
        require(1<=zoom<=1.25,"推近范围 1–1.25")
        w=round(540*zoom)*2
        h=round(960*zoom)*2
        if shot.get("fit"):
            scale="scale=1080:1920:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=0x102032"
        else:
            scale=f"scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2,crop=1080:1920"
        grade=shot.get("grade",{})
        br=float(grade.get("brightness",.012))
        sat=float(grade.get("saturation",1.035))
        require(abs(br)<=.1 and .6<=sat<=1.4,"请减小调色幅度")
        soft=",hqdn3d=1.3:1.1:2:1.6" if shot.get("soft") and not b else ""
        graph.append(f"[{k}:v:0]setpts=(PTS-STARTPTS)/{vspeed},fps=30,{scale},setsar=1,format=yuv420p,eq=brightness={br}:saturation={sat}:contrast=1.025{soft},tpad=stop_mode=clone:stop_duration=0.12,trim=end_frame={count},setpts=N/(30*TB)[v{j}]")
        graph.append(f"[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,atempo={rate},apad,atrim=end_sample={count*1600},afade=in:d=0.006,afade=out:st={length-.009}:d=0.009,asetpts=N/SR/TB[a{j}]")
        parts.append(f"[v{j}][a{j}]")
        rows=subtitles(base/shot["srt"]) if shot.get("srt") else shot.get("subs",[])
        for lo,hi,text in rows:
            if hi<=x or lo>=y:
                continue
            require(lo>=x-.025 and hi<=y+.025,"切点穿过字幕，请核对原话并拆句")
            left=offset+max(0,(lo-x)/rate)
            right=offset+min(length,(hi-x)/rate)
            require(right-left>=.08 and (not captions or left>=captions[-1][1]-.001),"字幕重叠或过短")
            captions.append([left,right,text])
        for event in shot.get("events",[]):
            require(x<=event["at"]<y,"镜头动效超出原片区间")
            events.append(dict(event,at=offset+(event["at"]-x)/rate))
        frames+=count
        timeline.append(dict(source=shot["file"],start=x,end=y,rate=rate,output=[offset,frames/30],broll=b))
    total=frames/30
    events+=cfg.get("events",[])
    require(all(0<=e["at"]<total for e in events),"动效超出成片时长")
    if not cfg.get("allow_no_subs"):
        require(captions,"缺少字幕，请填 subs 或 srt，明确不加字幕时可用 allow_no_subs")
    save(out/"timeline.json",timeline)
    (out/"captions.srt").write_text("\n\n".join(f"{j+1}\n{stamp(l)} --> {stamp(h)}\n{t.replace('*','')}" for j,(l,h,t) in enumerate(captions))+"\n",encoding="utf-8-sig")
    font=cfg.get("font") or {"Windows":"Microsoft YaHei","Darwin":"PingFang SC"}.get(platform.system(),"Noto Sans CJK SC")
    graphics(out/"motion.ass",font,style,cfg.get("title",""),captions,events,total,stamp)
    graph.append("".join(parts)+f"concat=n={len(parts)}:v=1:a=1[raw][voice]")
    video="raw"
    if cfg.get("logo"):
        logo=base/cfg["logo"]
        require(logo.is_file() and logo.suffix.lower()==".png","请提供透明 PNG")
        idx=add(logo)
        graph.extend([f"[{idx}:v]scale=166:-2[logo]",f"[raw][logo]overlay=52:112[branded]"])
        video="branded"
    fonts=""
    if (CACHE/"fonts").is_dir() and any((CACHE/"fonts").glob("*.[ot]tf")):
        shutil.copytree(CACHE/"fonts",out/"fonts")
        fonts=":fontsdir=fonts"
    graph.append(f"[{video}]ass=motion.ass{fonts},fps=30,tpad=stop_mode=clone:stop_duration=0.1,trim=end_frame={frames},format=yuv420p[video]")
    graph.append("[voice]highpass=f=75,acompressor=threshold=0.13:ratio=2:attack=10:release=150:makeup=1.3,loudnorm=I=-15:LRA=7:TP=-2,aresample=48000[spoken]")
    mix=["[spoken]"]
    if cfg.get("sfx",True) and effects(out/"effects.wav",events,total):
        fx=add(out/"effects.wav")
        graph.append(f"[{fx}:a]aformat=channel_layouts=stereo[fx]")
        mix.append("[fx]")
    bg=cfg.get("music")
    if bg:
        require(bg.get("supplied") is True and bg.get("sync_requested") is True,"仅同步本次已提供并指定的配乐")
        path=(base/bg["file"]).resolve()
        _,a,d=probe(path)
        start=float(bg.get("start",0))
        gain=float(bg.get("db",-24))
        require(a and 0<=start<d and -45<=gain<=-12,"检查配乐音轨、起点、音量")
        span=min(total,d-start)
        mid=add(path,start,span)
        graph.append(f"[{mid}:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,volume={gain}dB,afade=in:d=0.2,afade=out:st={max(0,span-.6)}:d=0.6[bed]")
        mix.append("[bed]")
    graph.append("".join(mix)+f"amix=inputs={len(mix)}:duration=first:normalize=0,alimiter=limit=0.82:level=0:latency=1,apad,atrim=end_sample={frames*1600},asetpts=N/SR/TB[audio]")
    (out/"graph.txt").write_text(";\n".join(graph),encoding="utf8")
    final=out/"master.mp4"
    ff(*inputs,"-filter_complex_script","graph.txt","-map","[video]","-map","[audio]","-map_metadata","-1",
       "-c:v","libx264","-threads","5","-preset","veryfast","-crf","17","-g","60","-c:a","aac","-ar","48000","-b:a","192k","-movflags","+faststart",final,cwd=out)
    report=check(final,frames)
    save(out/"qc.json",report)
    ff("-i",final,"-vf","scale=540:960","-c:v","libx264","-preset","veryfast","-crf","24","-c:a","copy","-movflags","+faststart",out/"preview.mp4")
    ff("-ss",str(min(.75,total/2)),"-i",final,"-frames:v","1","-q:v","2",out/"cover.jpg")
    ff("-i",final,"-vf",f"select='eq(n,0)+eq(n,{frames//3})+eq(n,{2*frames//3})+eq(n,{frames-1})',scale=216:384,tile=4x1","-frames:v","1",out/"review.jpg")
    if bg:
        history=CACHE/"music/history.json"
        history.parent.mkdir(exist_ok=True,parents=True)
        save(history,((load(history) if history.exists() else [])+[bg.get("id",path.stem)])[-100:])
    print(final,report)

def batch(folder,out):
    plans=sorted(folder.glob("*.plan.json"))
    require(plans,"批量计划须以 .plan.json 结尾")
    out.mkdir(exist_ok=False,parents=True)
    for p in plans:
        render(p,out/p.name[:-10])
    with zipfile.ZipFile(out/"review.zip","x") as z:
        for p in plans:
            stem=p.name[:-10]
            for f in ("master.mp4","captions.srt","qc.json","cover.jpg"):
                z.write(out/stem/f,stem+"/"+f)
    with zipfile.ZipFile(out/"review.zip") as z:
        require(z.testzip() is None and len(z.namelist())==len(plans)*4,"打包校验失败")

def main():
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest="action",required=True)
    sub.add_parser("doctor")
    for name in ("scan","prepare","render","batch","qc","pool"):
        s=sub.add_parser(name)
        s.add_argument("source",type=Path)
        if name not in ("qc","pool"):
            s.add_argument("out",type=Path)
        if name=="prepare":
            s.add_argument("--srt",type=Path)
            s.add_argument("--transcribe",action="store_true")
        if name=="pool":
            s.add_argument("--platform",required=True)
    args=parser.parse_args()
    act=args.action
    if act=="doctor":
        return doctor()
    require(executable("ffmpeg") and executable("ffprobe"),"请先执行 doctor")
    src=args.source.resolve()
    if act=="qc":
        return print(json.dumps(check(src),ensure_ascii=False))
    if act=="pool":
        return music(src,args.platform)
    out=args.out.resolve()
    if act=="prepare":
        return prepare(src,out,args.srt,args.transcribe)
    {"render":render,"batch":batch,"scan":scan}[act](src,out)

if __name__=="__main__":
    try:
        main()
    except (OSError,RuntimeError,ValueError,KeyError) as e:
        sys.exit("未完成，请检查配置或素材。"+str(e))
