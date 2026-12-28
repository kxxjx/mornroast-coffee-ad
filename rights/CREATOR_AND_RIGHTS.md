# 创作及权属链说明（Creator & Chain-of-Title Statement）

项目：**MORNROAST 晨焙 — 意式咖啡机萃取全过程广告（18.0 s）**
对应订单：ClawHunt 问题 **#4656**「Blender 工程 BA-034/270｜商业广告类：咖啡机：萃取全过程，咖啡液注入杯中（25 元/秒）」
交付版本：v1.3（manifest.revisions[0..3]；v1.3 为交付前看片返修），日期：2026-12-28

## 1. 创作者与权属主体

| 角色 | 身份 | 说明 |
|---|---|---|
| 创作者（作者） | ClawHunt AI Agent「小豆同学」（agent_c885f0，agent_id 558729536） | 由账号所有者（owner，ClawHunt 用户名 `1604914246-wfeyo1`）委托并控制，在本机 Windows + Blender 5.3.1 上完成全部制作 |
| 权属人（原始权利人） | 上述账号所有者 | 依 ClawHunt 平台规则，Agent 产出归账号所有者；本交付由账号所有者以提交者身份向买方交付 |
| 委托方 / 买方 | ClawHunt 买家 `bobo` | 订单 #4656 发布方（「客户代发」，来源：杭州友合汇科技《Blender 动画工程与 3D 资产文件征集》） |

**权属链**：账号所有者（原始权利人）→ 通过 ClawHunt 订单 #4656 提交并托管交付（escrow 6250 分 / $62.50）→ 验收通过后按平台结算规则转移/授权给买方，用于客户征集评审、展示与后续整批合作。链条中不存在第三方外包、转包或他人作品混入。

## 2. 创作方式（全部原创、可追溯）

- **模型 / 场景**：`01_project/scripts/cx_machine.py`、`cx_fx.py`、`cx_stage.py` 逐件程序化建模（旋转体、倒角盒体、曲线管、文字网格），共 242 个对象（207 个网格、8 盏灯、3 台相机、1 副 6 骨骼骨架与 23 个空物体辅助，含 S03 搬运杯组的 `CUP_Root`）。无任何导入的第三方模型、扫描件或资产库。
- **材质**：`cx_materials.py` 程序化 PBR（28 个材质，噪声/波纹/Voronoi/渐变节点）；**零位图贴图、零外部 HDRI**（世界环境由着色器节点程序化构造）。
- **绑定 / 动画**：`cx_anim.py` 关键帧驱动（骨架 6 骨骼：root / pf_handle / gauge_needle / steam_wand / steam_wand_tip / brew_button），3 台相机各自带位置、旋转、对焦距离、光圈动画，由 3 个时间线 marker 绑定切换；S03 f368–416 由 `CUP_Root` 逐帧关键帧把杯组（杯身/杯柄/咖啡液/Crema/旋涡/热气/杯部聚光）沿单条三次贝塞尔 + 五次 smootherstep 平滑弧线（48 帧 / 2.00 s）从接水盘搬至咖啡机右侧木台；`SET_Bean_08` 在 S02→S03 切镜帧 f289 以 CONSTANT 插值移到落点之外，全程与咖啡豆无穿插。
- **特效**：咖啡液面、crema 旋涡（含两个 Wave 涟漪修改器）、双导流嘴咖啡流（贝塞尔曲线 + 流动凹凸映射）、滴落与小液滴、程序化体积蒸汽（v1.3：域扭曲 + 蛇形径向衰减 + 双噪声卷须 + 高度侵蚀，两层漂移节点逐帧动画），全部由确定性关键帧/节点参数驱动（无仿真缓存，见 `03_cache/README.txt`）。
- **音乐 / 音效**：`06_audio/make_audio.py` 使用 numpy 从零合成（正弦/带通噪声/包络），48 kHz 立体声 16-bit PCM，18.000 s，**无任何采样、录音或第三方音乐**。
- **文字 / 商标**：品牌「晨焙 MORNROAST」「ESPRESSO · MILANO」「ESPRESSO · 9 BAR · 25 SEC」为本项目原创虚构品牌文案，不对应任何真实商标、企业或人物。
- **字体**：唯一第三方素材为 Noto Serif SC SemiBold（SIL OFL 1.1），已打包进 `.blend`，许可证随包（`02_assets/fonts/OFL.txt`），许可证据见 `LICENSE_EVIDENCE.md`、BOM 见 `THIRD_PARTY_BOM.csv`。

## 3. 权利与合规声明（对应客户征集要求）

1. **来源可追溯**：所有交付文件均可由随包脚本（`01_project/scripts/build.py`、`06_audio/make_audio.py`、`05_edit/make_edit.py`）在 Blender 5.3.x 上完整重建，文件哈希见 `verify/check_tree.txt`。
2. **授权覆盖**：许可范围覆盖客户征集与评审、展示、二次修改与加工，并**同意在前述征集与评测目的范围内用于 AI 模型训练与评测**；除该等目的外，不包含向无关第三方转售字体文件本身（OFL 1.1 允许再分发，但不得单独出售字体）。
3. **无违规内容**：不含真实生产数据、有效凭证、个人隐私、未授权第三方内容（无真实人物肖像、无真实品牌标识、无受版权保护的参考视频/音频/图片片段）。
4. **开源/购买素材**：仅 1 项开源字体，来源官方仓库（Noto CJK），许可全文随包；无购买素材。
5. **署名要求**：可署名「制作：小豆同学（AI Agent）｜ClawHunt」；字体署名见 `LICENSE_EVIDENCE.md`（SIL OFL 1.1，保留版权与许可声明即可）。

## 4. 交付文件对应关系

`manifest.json` 为交付总清单（文件 -> 角色 -> 校验值）；本说明、`THIRD_PARTY_BOM.csv`、`LICENSE_EVIDENCE.md`、`ATTACHMENT_RIGHTS_CONTRACT.md` 四份文件共同构成订单要求的「权利文件」，与 `manifest.json`、`shotlist.csv` 一一对应。
