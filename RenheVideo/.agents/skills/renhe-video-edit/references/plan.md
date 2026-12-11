# 剪辑计划的字段与命令

使用 Python 3.10 以上版本，项目根目录运行 `python run.py`，若只复制了技能则以 `python scripts/edit.py` 替换。文件统一用 UTF-8。先执行 doctor。路径相对计划文件，允许使用本地绝对路径。每次用新的输出目录。可复制 assets/example.plan.json，将演示文件、数据和文字换成真实内容。

```text
python run.py doctor
python run.py scan local/raw local/index.json
python run.py prepare local/raw/01.mp4 local/take01 --srt local/raw/01.srt
python run.py prepare local/raw/02.mp4 local/take02 --transcribe
python run.py render local/take01/plan.json local/review01
python run.py batch local/plans local/batch01
python run.py qc local/review01/master.mp4
python run.py pool local/music/tracks.json --platform 抖音
```

## 计划

- speed 是输出总倍速，默认 1.15。shots 每段的 rate 默认 1，实际速度等于两者相乘。已加速成片选择 1。普通语速先试 1.15，密集政策和数字调低。原始 6 条是分段调速后统一再提速，复剪不可再次叠加。
- style 取 field、explain、budget、ai 或 legacy，影响颜色和旧框。legacy 另需 legacy_requested 为 true。标题 title 以 | 分为最多两行，默认露出约 3 秒。可指定 font 字体家族名。可选 logo 为透明 PNG。中文字体必须实际存在。结构与事件需要按题意写进计划，不靠风格名称自动生成。
- shots 是按顺序排列的保留段。每段 file、start、end 使用原始秒数，允许跨文件。每段 zoom 为 1–1.25，fit 为 true 时完整容纳横屏。soft 表示轻降噪。grade 可填 brightness 与 saturation。broll 对象填 file、start，覆盖该段画面，保留主声。默认空镜正常速度，和主声已经对齐的无声底片用 sync 为 true。空镜不足请补拍、换镜或缩短。
- subs 形如 [[1.2,2.8,"看清*实际支出*"]]，星号成对突出关键词。或用 srt 字段引用原片 SRT。切点不能从字幕中间穿过。先把长句按实际发声拆开，每条尽量 8–13 字。只有明确无字幕才设 allow_no_subs 为 true。
- events 顶层 at 使用成片秒数，镜头内部 events 的 at 使用该段原片秒数。duration 总是展示秒数。kind 支持 pop、slide、type、steps、chart、cta。每个事件填 text，steps 加 items 字符串列表，chart 加 items 二元数组，最多三项。示例为 [["预算",10000],["实际",12000]]。显式标注演示数据。检查相邻卡片是否重叠，不要让长标签侵占口播字幕。sound 可选 click、tap、swish、page、none。顶层 sfx 为 false 可关全部音效。
- 仅在用户指定同步其已提供的音频时，填写 music 对象，例如 {"id":"track-a","file":"music/take.wav","start":0,"db":-24,"supplied":true,"sync_requested":true}。不自动下载、选用、补全、循环曲目。省略该对象就不添加配乐。原声若带现场音乐，要求提供干声。
- 批量入口只读同一层 *.plan.json。按题号、主题、开头版本、速度、修订号命名。每条输出一个子目录，审片包内含 master.mp4、captions.srt、cover.jpg、qc.json。timeline.json、decisions.json、motion.ass、graph.txt、effects.wav、preview.mp4 和 review.jpg 等按需在本地保留。决策和日志可能含路径，不对外分享。移动计划文件时按新目录更新相对路径。

## 更新音乐记录

在 local/music/tracks.json 中保存数组，空库用 []。每条示例如下，日期、来源、排名和用途需据实填写。清单只用于筛选，不会把候选自动混入视频。用户指定要同步的文件可以直接写入计划。

```json
[{"id":"示例编号","file":"已提供的音频.wav","platforms":["抖音"],"checked":"2000-01-01","source":"榜单截图或记录","rank":1,"scope":"据实际授权填写","expires":"2000-01-02","supplied":false}]
```

checked 是核查热度日期，expires 是使用截止日，无截止日期可省略。平台、范围、音源和近期使用记录独立检查。建议团队用统一曲目 ID。默认只列近七天有记录、未过期、标为已提供且文件存在的候选，跳过最近五次配乐输出。人工核对 scope 是否允许当前用途。
