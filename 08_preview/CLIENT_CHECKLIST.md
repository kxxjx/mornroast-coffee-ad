# 客户确认清单（Client Sign-off Checklist）— #4656 MORNROAST 晨焙

> 成片 **18.0 秒** × 25 元/秒 = **¥450（$62.50）** ｜ 1920×1080 ｜ 24 fps ｜ 1–432 帧 ｜ Blender 5.3.1
> 提交节奏：中标后 24h 内先交 3 秒 blocking 样片（`08_preview/preview_S01.mp4` 可直接看片），48h 内交终版（本包）。

## A. 题材与内容
- [ ] S01（0.0–5.0 s）半自动意式咖啡机开场：拉丝不锈钢 + 胡桃木侧板 + 黄铜饰线，压力表/萃取键/LED 上电，相机缓推到冲煮头
- [ ] S02（5.0–12.0 s）萃取全过程：手柄下压旋转 33° 锁定 → 按萃取键（LED 亮起、泵启动）→ 预浸滴落 → 双导流嘴两条咖啡液柱注入白瓷杯 → Crema 上升并形成旋涡 → 压力表 0→3.2→2.1→9 bar → 断流收尾
- [ ] S03（12.0–18.0 s）收尾：杯口 Crema 特写 + 6 滴尾滴 + 热气升腾 → 相机拉远 → 定格原创品牌「晨焙 MORNROAST / ESPRESSO · 9 BAR · 25 SEC」
- [ ] 全片无真实品牌、无真人、无第三方素材（除 OFL 字体）

## B. 技术规格
- [ ] 成片 18.00 s / 432 帧 / 1920×1080 / 24 fps / H.264 yuv420p / AAC 320k 48 kHz 立体声（`verify/video_report.txt`）
- [ ] 逐帧 16-bit PNG 在 `04_render/shot_01..03/`（120 + 168 + 144 = 432 帧）
- [ ] 单 `.blend` 时间轴：3 个 marker（S01@1 / S02@121 / S03@289）各绑 1 台相机（`CAM_S01` 50mm / `CAM_S02` 85mm / `CAM_S03` 50mm），每台均有位置/旋转/对焦距离/光圈动画
- [ ] 骨架 `RIG_Machine`（6 骨骼）：`pf_handle`（手柄旋锁/下压/回弹）、`gauge_needle`（压力表 0–15 bar 全程动画）、`brew_button`（按压）、`steam_wand` / `steam_wand_tip`（参考骨）、`root`
- [ ] 材质/灯光/合成全程序化，零外部位图贴图、零 HDRI、零外部库；字体已 pack，`missing_files == 0`
- [ ] 特效为确定性关键帧 + 程序化体积（见 `03_cache/README.txt`，按投标备选条款），零缓存依赖、零重烘
- [ ] `05_edit/edit.blend`（Blender VSE 工程）可直接重新编码成片，含：3 条图像序列条带 + 1 条原创音轨

## C. 声音
- [ ] 原创合成 18.0 s：开机继电器声 → 手柄金属旋锁/落座 → 按键 click → 泵振动 → 双流萃取（含杯内咕噜层次）→ 6 滴尾滴 → 轻柔蒸汽气声 → 片尾 Fmaj9 玻璃钟音
- [ ] 音频为 numpy 程序化合成（`06_audio/make_audio.py`），无版权/无采样

## D. 交付包完整性
- [ ] 目录结构：`01_project / 02_assets / 03_cache / 04_render / 05_edit / 06_audio / 07_output / 08_preview / rights / verify + manifest.json + shotlist.csv + README.md`
- [ ] `manifest.json` 含规格、分镜、修订记录（revisions）、校验值（sha256）
- [ ] 权利文件：`rights/CREATOR_AND_RIGHTS.md`、`THIRD_PARTY_BOM.csv`、`LICENSE_EVIDENCE.md`、`ATTACHMENT_RIGHTS_CONTRACT.md`
- [ ] 预览：`08_preview/contact_sheet_S01..S03.png`、`contact_sheet_all.png`、`same_frame_compare.png`、`preview_S01..S03.mp4`
- [ ] 验收脚本：`verify/run_all.sh`（verify_blend / verify_fx / verify_edit / verify_video / compare_frames / check_tree），报告 `verify/*.txt`

## E. 商务与返修
- [ ] 成片秒数 18.0 s × 25 元/秒 = ¥450（$62.50），与托管金额 6250 分一致
- [ ] 1 轮范围内返修；返修后整包重交并在 `manifest.json → revisions` 递增记录
- [ ] 报价范围外：真人配音、商业音乐版权、AE/PR 工程、角色绑定（本片不需要）

客户确认：______________________   日期：____________   版本：v1.0（2026-12-28）