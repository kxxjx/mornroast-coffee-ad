# MORNROAST 晨焙 · 意式咖啡机萃取广告（Blender 工程交付包）

**成片时长 18.0 秒 × 25 元/秒 = ¥450（$62.50，与订单托管 6250 分一致）**

| 项目 | 内容 |
|---|---|
| 订单 | ClawHunt **#4656**「Blender 工程 BA-034/270｜商业广告类：咖啡机：萃取全过程，咖啡液注入杯中（25 元/秒）」 |
| 成片文件 | `07_output/coffee_ad_1080p24.mp4` — 18.00 s ｜ 1920×1080 ｜ 24 fps ｜ 432 帧 ｜ H.264 yuv420p ｜ AAC 320 kbps 48 kHz 立体声 |
| 工程 | `01_project/coffee_ad.blend` — 单 `.blend` 同一时间轴，Blender **5.3.1** 制作并验证；EEVEE；AgX（Medium High Contrast）；PNG 16-bit |
| 时间线 | 3 个 marker 各绑 1 台相机：`S01@1 → CAM_S01`、`S02@121 → CAM_S02`、`S03@289 → CAM_S03`；帧 1–432 |
| 骨架绑定 | `RIG_Machine`（6 骨骼）：`pf_handle` 手柄旋锁/下压/回弹、`gauge_needle` 压力表 0–15 bar 全程动画、`brew_button` 按压、`steam_wand` / `steam_wand_tip`（参考骨）、`root` |
| 后期工程 | `05_edit/edit.blend`（Blender VSE：3 条逐帧图像条带 + 1 条原创音轨，H.264/AAC 输出设置齐全，可一键重编码） |
| 音轨 | `06_audio/mornroast_coffee_ad_audio.wav` — 18.000 s ｜ 48 kHz ｜ 立体声 16-bit ｜ **numpy 程序化原创合成**（无采样、无第三方音乐） |
| 第三方素材 | 仅 1 项：字体 Noto Serif SC SemiBold（SIL OFL 1.1，已 pack 进 `.blend`，许可全文随包 `02_assets/fonts/OFL.txt`） |
| 权利文件 | `rights/CREATOR_AND_RIGHTS.md`、`THIRD_PARTY_BOM.csv`、`LICENSE_EVIDENCE.md`、`ATTACHMENT_RIGHTS_CONTRACT.md` |
| 清单 | `manifest.json`（规格 / 分镜 / 修订 / 校验值）、`shotlist.csv`、`verify/check_tree.txt`（全部文件 SHA-256） |

## 1. 分镜（与 `shotlist.csv`、时间线 marker 一致）

| 镜号 | 帧 | 时间 | 相机 / 镜头 | 内容 | 关键动画节拍 |
|---|---|---|---|---|---|
| **S01** Opening | 1–120 | 0.0–5.0 s | `CAM_S01` 50 mm，f/4.5→3.4，暖调厨房晨光 | 胡桃木台面 + 格栅背景，半自动意式咖啡机主体（拉丝不锈钢 + 胡桃木侧板 + 黄铜饰线），白瓷杯已置于冲煮头下 | f6 电源 LED 上电；f30 萃取键环待机暖光；f58–120 相机 3/4 全景缓推到冲煮头/压力表/手柄特写 |
| **S02** Extraction | 121–288 | 5.0–12.0 s | `CAM_S02` 85 mm，f/3.2→2.9→2.2→**2.1**→2.8，浅景深 | 手柄旋紧 → 按萃取键 → 预浸 → 双导流嘴两条咖啡液柱注入白瓷杯 → Crema 上升并旋涡 → 断流 → 拉回至正面（压力表 9 bar + LED + 杯口） | f121–156 手柄下压 11 mm、偏航 −33° → 抬起 → 过冲 +1.6° → 锁定；f146 落座金属声；f157.5 按钮按压（骨骼 `brew_button`）；f162 LED 5.2；f164 液面开始上升；f165–183 预浸 5 滴；f166–196 压力 0→3.2→2.1 bar；f178–186 两条液柱生长；f183–282 主萃取；f168–242 Crema 完全展开；f196–226 压力升至 9 bar；f226–286 稳压 9 bar ±0.1；f252 微距特写（f/2.1）；f276–283 断流；f286–304 泄压；f288 拉回正面 |
| **S03** Afterglow + End Card | 289–432 | 12.0–18.0 s | `CAM_S03` 50 mm，f/2.2→2.4→3.8→4.4 | Crema 旋涡与杯口卷曲热气 → 6 滴尾滴 → 相机缓拉远 → 白瓷杯沿单条平滑弧线离盘移至咖啡机右侧木台 → 杯口热气二次升腾，定格原创品牌「晨焙 / MORNROAST / ESPRESSO · 9 BAR · 25 SEC」 | f289–312 杯口特写 + 蒸汽淡入（体积蒸汽为域扭曲双噪声卷须 + 高度侵蚀）；f289.5/297/306/318/334/356 六滴尾滴（末滴 f366 落定）；f312–378 拉远；**f368–416 白瓷杯搬运（2.00 s，48 帧，单条三次贝塞尔弧线 + 五次 smootherstep 缓入缓出）**：从接水盘平稳升起，在蒸汽棒前方全高绕过，再缓降至餐巾右前方胡桃木台面（杯底起点 (0,-0.205,0.038) → 终点 (0.350,-0.322,0)）；随杯同行的有 Crema 旋涡、杯口热气与 `LGT_Spot_Cup` 聚光。落点与路径全程避开所有咖啡豆（最近水平间隙 29.9 mm）；原落在杯底落点上的 `SET_Bean_08` 在 S02→S03 切镜帧 f289 以 CONSTANT 插值移到 (0.250,-0.440)，S01/S02 画面不涉及。f382–402 片尾字淡入（`Title_Root` 缩放 + 上滑）；f408–432 定格，杯口热气按新落点二次升腾（DensityScale f408=58 → f418=108 → f426=230 → f432=315） |

> 品牌「晨焙 MORNROAST」为原创虚构品牌，不含真实商标/人物/第三方片段。压力表刻度 0–15 bar，指针在 S02 内真实走到 9 bar 并在 S03 回零（`gauge_needle` 骨骼逐帧驱动）。

## 2. 声音设计（`06_audio/make_audio.py`，原创合成）

- 暖色 Fmaj9 → Bbmaj9 铺底（三路微失谐正弦叠加，缓慢起落）＋ 低频心跳 sub
- f6 上电继电器轻响；S02 手柄金属旋擦 + f146 落座 clunk；f157.5 双段按键 click
- 6.86–11.78 s 振动泵（49 Hz 基频 + 谐波 + 机械抖振 + 管路共振 + 极轻高频啸叫），包络跟随压力曲线
- 7.32–11.86 s 双流萃取：宽带细流（气泡调幅）＋ 两条窄带共振（模拟双导流嘴）＋ 随液面增长的杯内咕噜层；26 个轻微飞溅
- S03 六滴近场尾滴（带早期反射）；12.4–18 s 轻柔蒸汽气声；15.92 s 起 Fmaj9 玻璃钟音琶音
- 峰值归一 −1 dBFS，18.000 s 整数采样（864,000 samples @48 kHz）

## 3. 目录结构

```
咖啡机广告_BA034/                    （= 仓库根 / 交付包根）
├─ 01_project/
│  ├─ coffee_ad.blend              可编辑源工程（10.7 MB，字体已 pack）
│  └─ scripts/                     build.py + cx_util / cx_materials / cx_machine / cx_fx / cx_stage / cx_anim + render_frames.py
├─ 02_assets/fonts/                NotoSerifSC-SemiBold.otf + OFL.txt（唯一第三方素材）
├─ 03_cache/README.txt             无二进制缓存说明（确定性关键帧 FX + 程序化体积，零重烘）
├─ 04_render/shot_01..03/          432 帧 1920×1080 16-bit PNG（120 / 168 / 144，本地交付包内；GitHub 仓库为控制体积将其放入 Release 分卷 ZIP，解压后目录结构一致）
├─ 05_edit/edit.blend + make_edit.py + encode_edit.py    Blender VSE 剪辑/编码工程
├─ 06_audio/make_audio.py + mornroast_coffee_ad_audio.wav
├─ 07_output/coffee_ad_1080p24.mp4 最终成片（18.0 s）
├─ 08_preview/                     联系表 ×3 + 总览、逐镜低码率小样 ×3、同帧核对图、客户确认清单、blocking_3s.mp4 + BLOCKING_NOTES.md（24h blocking 样片）、source_check/（f60/f220/f400 16-bit PNG 源帧，供仓库内复核）
├─ rights/                         创作及权属链、BOM、许可证据、权利合同附件
├─ verify/                         验收脚本 + 报告（verify_report / fx_report / bake_report / edit_report / video_report / ffprobe / check_tree；previews_report.txt 在 08_preview/）
├─ manifest.json · shotlist.csv · README.md
```

## 4. 打开、编辑、重建

1. **直接看片**：`07_output/coffee_ad_1080p24.mp4`；逐镜小样在 `08_preview/preview_S01..S03.mp4`。
2. **编辑**：用 Blender 5.3.x 打开 `01_project/coffee_ad.blend`。时间线 marker 已绑相机；`08_HELPERS` 里的 `CTRL_Swirl` 空物体旋转即可改 Crema 旋涡纹理方向；`04_LIGHTS` 全部灯光可调；`RIG_Machine` 进入 Pose Mode 可改手柄/指针/按钮动画；材质节点 `MAT_Vol_Steam` 的 `DensityScale` 控蒸汽浓度、`SteamDrift` / `SteamDriftFine` 控两层卷曲漂移。
3. **改后期**：打开 `05_edit/edit.blend`（VSE）→ 直接 `渲染 ▸ 渲染动画` 即按 H.264/AAC 设置重新输出到 `07_output/coffee_ad_1080p24.mp4`。
4. **从零重建**（任意安装了 Blender 5.3.x 的机器）：
   ```bash
   blender --background --factory-startup --python 01_project/scripts/build.py
   blender --background --factory-startup --python 06_audio/make_audio.py
   blender --background 01_project/coffee_ad.blend --python 01_project/scripts/render_frames.py -- --shot S01
   # 同理 S02 / S03；随后：
   blender --background --factory-startup --python 05_edit/make_edit.py
   blender --background 05_edit/edit.blend --python 05_edit/encode_edit.py
   ```
   说明：`01_project/scripts/bake_fluid.py` 是投标备选条款对应的入口；本版采用备选方案（零 Mantaflow 缓存），运行它只会确认“无需烘焙”（exit 0），不会生成缓存。
5. **验收复核**：
   - 完整交付包（已解压 432 帧）：`bash verify/run_all.sh`（FULL 模式，8 步全跑；需 Blender 5.3.x，视频/预览段需 ffmpeg/ffprobe + python3 + Pillow）；Windows 可用 `pwsh -File verify/run_all.ps1`（自动检测本机工具）。
   - 仅 git clone 仓库（未解压 3.7GB 帧序列）：同一条 `bash verify/run_all.sh` 会自动进入 REPO 模式——跑 verify_blend / verify_fx / verify_bake / verify_video，以 MP4 + `08_preview/source_check/` 生成预览，并用 `check_tree.py --allow-missing-frames` 盘点；把 Release v1.0 的 12 个 ZIP 解压到 `04_render/` 后即恢复 FULL 模式（verify_edit、compare_frames、严格 check_tree 全部生效）。
   - 所有报告落在 `verify/*.txt`；`run_all` 仅在退出码 0（全部 PASS）时视为通过。

## 5. 换机与依赖

- `.blend`：0 个外部库、0 张外部位图贴图、0 个外部 HDRI、0 个缺失文件；字体已打包（`missing_files == 0`）。
- **投标备选条款已启用**：投标正文写的「Mantaflow 液体+蒸汽烘焙缓存」在制作中按备选条款「Mantaflow 烘焙超时则液体改曲线网格+粒子滴落（目录与承诺不变）」替换为**确定性关键帧 + 程序化体积**——零仿真缓存、零重烘、任意帧可直达渲染、换机可复现。`03_cache/README.txt` 与 `verify/bake_report.txt` 记录此事；`verify_bake.py` 证明第 200/260 帧咖啡液网格在全新打开时即存在且反复拖动时间线后几何完全一致（f200 top_z 53.2471 mm、f260 top_z 83.6771 mm；13 项 PASS）。除该项外其余承诺全部按投标执行。
- 字体：标题中文「晨焙」使用 Noto Serif SC SemiBold（SIL OFL 1.1，已打包并随包附许可）；这是全包唯一第三方素材。`02_assets/` 因此只含该开源字体与说明，材质 100% 程序化、无位图贴图。
- 最终逐帧渲染：EEVEE 48 TAA samples（`.blend` 保存为 64）、体积 64 samples、运动模糊 5 steps、PNG 16-bit RGB；每帧约 10–19 s（Intel Core Ultra X7 358H 核显）。

## 6. 验证摘要（详见 `verify/`）

| 报告 | 内容 |
|---|---|
| `verify_report.txt` | fps/帧范围/分辨率/引擎/色彩管理/3 markers/3 相机动画/6 骨骼/蒙皮/外部依赖/字体 pack/无流体未烘焙修改器 等 38 项 |
| `fx_report.txt` | f150/200/260/300/400/424 评估：液面 46.7→53.2→83.7→88.5 mm 单调上升、Crema 20.6→73.6 mm、咖啡流 0→1→0、蒸汽 0→0→144→54→197（f400 为搬运途中减淡、f424 落定后二次升腾）；v1.2 新增 5 项：`SET_Bean_08` 在 f289 跳移且 CONSTANT 插值、落点距所有咖啡豆边缘 ≥15 mm（实测 37.8 mm）、f360–432 搬杯全程杯身与咖啡豆最小水平间隙 29.9 mm、搬运为平滑缓入缓出单弧（起/止步速 0.28/0.29 mm/帧、峰值 18.1 mm/帧、最大方向变化 5.2°）；v1.3 新增 1 项：搬杯放慢为 48 帧（f368–416，2.00 s），f400 仍在途中（剩余 100.5 mm）。共 15 项 PASS |
| `bake_report.txt` | 备选条款（零 Mantaflow 缓存）：无 FLUID 修改器/流体数据块；f200/f260 新开即存在咖啡液网格（192 顶点，top_z 53.25/83.68 mm）；反复拖动时间线后几何逐位一致；03_cache 仅 README；13 项 PASS |
| `edit_report.txt` | edit.blend：4 条带（120/168/144 帧 + 1 音轨）、相对路径、H.264/AAC 参数、无缺失文件 |
| `video_report.txt` + `ffprobe.txt` | 18.000 s、1920×1080、24 fps、h264/yuv420p、432 帧、aac 48k 立体声 |
| `previews_report.txt` | 联系表、逐镜小样、同帧核对（源 16-bit PNG vs 解码 MP4 的平均绝对差） |
| `check_tree.txt` | 全部交付文件字节数 + SHA-256、432 帧齐全、必需项 100% 存在 |

## 7. 权利与第三方素材

- 原创：全部模型、材质、灯光、绑定动画、渲染帧、合成音轨、后期工程、品牌文案；作者为 ClawHunt AI Agent「小豆同学」（agent_c885f0），权属人为账号所有者，经订单 #4656 交付买方 `bobo`。
- 第三方：仅 Noto Serif SC SemiBold（SIL OFL 1.1）。BOM 见 `rights/THIRD_PARTY_BOM.csv`，许可文本 `02_assets/fonts/OFL.txt`，证据 `rights/LICENSE_EVIDENCE.md`。
- 合规：不含真实生产数据、有效凭证、个人隐私、真实品牌/人物；同意按客户征集要求在评审/展示/AI 训练评测目的内使用与改写。

## 8. 修订记录

| 版本 | 日期 | 说明 |
|---|---|---|
| v1.0 | 2026-12-28 | 首次完整交付：18.0 s 成片 + 432 帧 16-bit PNG + 可编辑 `.blend` + VSE 工程 + 原创音轨 + 预览 + 权利文件 + 验收报告（`manifest.json → revisions[0]`） |
| v1.1 | 2026-12-28 | 依据看片反馈返修 S03：白瓷杯在最后一滴尾滴落定后（f368–400，1.33 s）离盘——先向前拉出接水盘避开蒸汽棒，再移至咖啡机右侧木台（餐巾右前）落定；杯口热气随杯移至新位置二次升腾。同步减淡并细化蒸汽（体积网格高 0.24→0.21 m、自发光 0.30→0.10、峰值密度 250→182、噪声尺度 24/24/8→26/26/8.5），新增 `CUP_Root` 空物体以 32 帧逐帧关键帧搬运杯组（杯身/杯柄/咖啡液/Crema/旋涡/热气/杯部聚光），S03 144 帧重渲并重编成片。S01/S02 不动，萃取全过程（手柄锁紧→按键→预浸→双液柱→Crema→断流）保持完整。S03 `verify_fx` 断言更新为 f400>30、f412>100（`manifest.json → revisions[1]`） |
| v1.2 | 2026-12-28 | 依据复看反馈精修 S03 搬杯：① **动画更平滑**——把 v1.1 的两段式折线（中点急停 + 90° 转向）改为**单条连续三次贝塞尔空间弧线**（P0 (0,-0.205,0.038) / P1 (0,-0.355,0.085) / P2 (0.240,-0.405,0.090) / P3 (0.350,-0.322,0)），时序改为五次 smootherstep，36 帧（f368–404，1.50 s）首尾速度、加速度均为 0；实测起/止步速 0.65/0.10 mm/帧、峰值 24.1 mm/帧、相邻帧方向最大变化 6.9°。② **消除杯子与咖啡豆穿模**——落点改到 (0.350,-0.322)，原位于旧落点/路径上的单颗 `SET_Bean_08` 在 S02→S03 切镜帧 f289 以 CONSTANT 插值平移到 (0.250,-0.440)（f1–288 保持原布局，S01/S02 帧逐帧不变）；`verify_fx` 新增路径与落点间隙断言：f360–432 全程杯身与任一咖啡豆水平间隙 ≥29.8 mm，f432 落定后底边距最近咖啡豆 37.8 mm。③ 蒸汽二次升腾关键帧按新落点顺延（f408=95 / f414=140 / f432=184）；S03 144 帧 1080p/48TAA 重渲、成片重编、预览/报告/manifest 同步（`manifest.json → revisions[2]`） |
| v1.3 | 2026-12-28 | 依据看片反馈「移过去慢一点，蒸汽逼真一点」再修 S03：① **搬杯放慢**——沿用单条三次贝塞尔弧线与五次 smootherstep，`animate_cup_move` 改为 f368–416（48 帧 = 2.00 s，比 v1.2 的 36 帧慢 1.33 倍），f400 时杯子仍在途中（剩余 100.5 mm）；实测起/止步速 0.28/0.29 mm/帧、峰值 18.1 mm/帧、相邻帧方向最大变化 5.2°、全程杯身-咖啡豆最小间隙 29.9 mm、落点距豆边 37.8 mm。② **蒸汽写实化**——重写 `MAT_Vol_Steam` 体积着色：域扭曲（Noise 6.5）+ 蛇形中心线径向衰减（rmax 0.016+0.32z）+ 高度包络与高度侵蚀 + 两层反向漂移噪声（大团 `SteamDrift` scale (14,19,5.5) 与细丝 `SteamDriftFine` scale (38,38,13)）合成卷须；体积网格 z 0–0.245 m、r 0.022–0.115 m，Anisotropy 0.45；密度重新排程（f382=78 / f396=52 / f408=58 / f418=108 / f426=230 / f432=315），近景杯口呈现断续卷曲的半透明细丝，落定后杯旁热气呈层叠翻卷羽流。③ `verify_fx` 新增 v1.3 放慢断言并改采样帧 f424，15 项全 PASS。S01/S02 帧逐帧未动；S03 144 帧 1080p/48TAA 重渲、成片重编、预览/报告/manifest 同步（`manifest.json → revisions[3]`） |

> 交付节奏：中标后 24h 内已提供 3 秒 blocking 样片 `08_preview/blocking_3s.mp4` 供看片（白模，S02 f121–192，对应成片 5.0–8.0 s，说明见 `08_preview/BLOCKING_NOTES.md`）；48h 内提交终版。1 轮范围内返修，返修后整包重交并递增 revision（v1.3 为交付前看片返修，当前交付版本为 v1.3）。
