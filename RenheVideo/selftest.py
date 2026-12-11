"""Offline smoke test. Uses only generated test patterns and ambient noise."""
from pathlib import Path
import tempfile,subprocess,sys,shutil,json
root=Path(__file__).resolve().parent
skill=root/".agents"/"skills"/"renhe-video-edit"
sys.path.insert(0,str(skill/"scripts"))
import edit
def run(*args):
    subprocess.run([sys.executable,str(skill/"scripts"/"edit.py"),*args],check=True)
def test():
    run("doctor")
    with tempfile.TemporaryDirectory(prefix="rh-") as folder:
        p=Path(folder)
        edit.ff("-f","lavfi","-i","testsrc2=s=360x640:r=30:d=9","-f","lavfi","-i","anoisesrc=color=pink:amplitude=0.16:d=9","-c:v","libx264","-preset","ultrafast","-c:a","aac",p/"talk.mp4")
        edit.ff("-f","lavfi","-i","testsrc2=s=640x360:r=25:d=4","-an","-c:v","libx264",p/"desk.mp4")
        plan=p/"01.plan.json"
        shutil.copy(skill/"assets"/"example.plan.json",plan)
        run("scan",p,p/"index.json")
        assert len(edit.load(p/"index.json"))==2
        srt=p/"speech.srt"
        srt.write_text("1\n00:00:00,000 --> 00:00:02,300\n示例字幕\n",encoding="utf8")
        run("prepare",p/"talk.mp4",p/"prep","--srt",srt)
        assert edit.load(p/"prep/plan.json")["shots"][0]["subs"][0][-1]=="示例字幕"
        run("batch",p,p/"review")
        q=p/"review/01"
        assert int(edit.load(q/"qc.json")["frames"])==210
        assert edit.subtitles(q/"captions.srt")[-1][1]==7.0
        assert (p/"review/review.zip").exists()
        assert (q/"effects.wav").stat().st_size>100
        assert (q/"review.jpg").stat().st_size>5000
        if len(sys.argv)>1:
            shutil.copy(q/"review.jpg",sys.argv[1])
        invalid=edit.load(plan)
        invalid["shots"][0]["end"]=20
        edit.save(plan,invalid)
        try:
            edit.render(plan,p/"invalid")
        except ValueError as e:
            assert "镜头" in str(e)
        else:
            raise AssertionError("越界未拦截")
        print("PASS  本地预处理、原声与空镜、动效音效、字幕、变速、验片、打包和越界检查")
if __name__=="__main__":
    test()
