# 仁和竖屏快剪

一套本地运行的中文竖屏口播剪辑流程。导入视频与字幕，按原片时间选段和匹配实拍，添加动态文字、对比图、步骤卡及短音效，然后输出 1080×1920、30 帧成片、手机预览、字幕与质检记录。需要人工确认选段、口播准确性、画面隐私和字幕效果。

## 换电脑

- **已有 Windows 离线目录**　将整个目录复制到自己的 Windows x64 电脑，保留隐藏的 `.agents` 和私有的 `local`，双击 `check.cmd`。运行 `run.cmd doctor` 可查看实际调用的本地工具。确保系统已装中文字体。
- **从 GitHub 获取**　下载仓库后进入 `RenheVideo` 子目录。普通剪辑依赖 Python 3.10+、FFmpeg（含 libass、libx264）、ffprobe 和中文字体。可复用兼容电脑上已有的本地工具；本项目无需 pip 依赖或独立显卡。公开仓库不分发软件、模型、私有工程或媒体。
- **直接用命令行**　在本目录执行下面的命令。Windows 离线版把 `python run.py` 替换为 `run.cmd`，相对路径按项目根目录解析。检查并编辑生成的计划后再渲染，原片不会被覆盖。

```text
python run.py doctor
python run.py prepare local/raw/talk.mp4 local/take01 --srt local/raw/talk.srt
python run.py render local/take01/plan.json local/review01
```

## 日常使用

1. 在项目根目录双击 check.cmd 或执行 `python selftest.py`。自检会用测试画面和噪声剪一条 7 秒短片，不使用真人素材。
2. 在 Codex 打开本项目，指明素材目录并输入「用 $renhe-video-edit 按题号剪竖屏，真人开头和结尾，正文以实拍和图解为主，先出无配乐审片版」。
3. 纯命令行使用 [计划说明](.agents/skills/renhe-video-edit/references/plan.md)。附 [现场清单](.agents/skills/renhe-video-edit/references/shoot.md)、[六条片的风格说明](.agents/skills/renhe-video-edit/references/director.md) 与 [示例](.agents/skills/renhe-video-edit/assets/example.plan.json)。

本地工具和工作数据放在 local 下。bin 放对应操作系统的 ffmpeg、ffprobe 和可选 whisper-cli。models/whisper.bin 放已有兼容模型。fonts 可放有权使用的中文字体。skills 放已有扩展。music 只放自备音频、tracks.json 和 history.json。projects 放私有计划和素材。也可设置 RH_HOME 指向现有缓存。不自动下载。若有 SRT，无需转写程序或模型。

在兼容设备间复制允许复用的缓存，换操作系统时要使用目标平台的二进制文件。仓库仅保存代码与示例。原素材和模型不随仓库迁移。

## 定稿后自动配封面

在 Codex 中明确选定成片后，工作流会为每条定稿制作一张 9:16 正式封面。人脸、大标题和居中偏上的仁和会计 Logo 都要经得住居中 3:4 裁切。AI 题材采用科技场景，财会题材采用商务办公场景。视频与正式封面同名配对，例如 `成片名.mp4` 和 `成片名.png`。

品牌原图仅保存在私有的 `local/brand/`，自定义缓存时为 `RH_HOME/brand/`。换机可直接连同私有目录复制。根据 Logo 实际落点的背景明暗选用原图，浅底用红图标黑字版，深底用红图标白字版。背景复杂时调整落点或衬底，确保小字可读。

仅运行命令行 `render` 或 `batch` 会生成审片用的截图。正式封面由定稿后的助手流程制作，使用绘图功能时需要有相应的可用权限。批量交付前逐条核对主角、标题、配对文件和裁切结果。
