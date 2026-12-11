from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent/".agents"/"skills"/"renhe-video-edit"/"scripts"))
from edit import main
if __name__=="__main__":
    try:
        main()
    except (OSError,RuntimeError,ValueError,KeyError) as exc:
        sys.exit("未完成，请检查配置或素材。"+str(exc))
