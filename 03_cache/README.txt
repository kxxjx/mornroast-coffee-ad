03_cache — 仿真与烘焙缓存说明
================================

本交付包【不包含二进制仿真缓存】，原因如下：

1. 按投标文件中的备选条款（已写入投标 proposal）：
   「Mantaflow 烘焙超时则液体改曲线网格 + 粒子滴落（目录与承诺不变）」。
   本片液体、Crema、咖啡流、滴落、蒸汽全部采用**确定性关键帧 + 程序化体积**实现：
   - 咖啡液面：FX_Coffee_Liquid 圆台网格，keyframe scale（xy 随液面半径收缩，z 随液位上升），f164→f282 单调上升；
   - Crema：FX_Crema_Top 径向网格（72×30 环）+ 2 个 Wave 修改器（Ripple_L / Ripple_R，impact 点位于双导流嘴正下方），
     材质以 CTRL_Swirl 物体坐标驱动“虎纹”旋涡与 Voronoi 气泡；
   - 咖啡流：Stream_L / Stream_R 贝塞尔曲线管（bevel_depth 1.55 mm），bevel_factor_end 0→1（f178–186）/ 1→0（f276–283），
     底部控制点逐帧跟随液面；材质内 FlowMapping 的 Z 位移做线性关键帧形成向下流动的凹凸；
   - 滴落：11 个 FX_Drip_* 球体（预浸 5 滴 f165–182 + S03 收尾 6 滴 f289.5–356），逐个带下落/拉伸关键帧；
   - 飞溅：18 个 FX_Splash_* 微液滴（f188–274 随机抛物线）；
   - 蒸汽：FX_Steam_Plume 封闭锥形体积网格 + MAT_Vol_Steam（Principled Volume；噪声斑纹 × 径向/高度遮罩 × DensityScale 主控），
     SteamDrift 的 Mapping Location 关键帧（上升 + 左右轻摆）驱动缕状流动；f282 起淡入，f400 后稳定。
2. 因为没有任何仿真/烘焙步骤，所以：
   - 换机打开 `.blend` 不会出现缺失缓存、版本不兼容缓存或“需要重新烘焙”的提示；
   - 任意一帧都可以直接跳转渲染，不依赖时间轴顺序；
   - 重建场景只需 `01_project/scripts/build.py`（< 1 秒生成全部对象与关键帧）。

验证：
- `verify/verify_fx.py` 在 f150 / 200 / 260 / 300 / 400 上评估 depsgraph，确认咖啡液网格存在、液面单调上升、
  Crema 面积增长、咖啡流开合正确、蒸汽密度在 S03 生效，且全文件 FLUID 修改器数量为 0（报告见 `verify/fx_report.txt`）。
- `verify/verify_bake.py`（对应投标验收步骤②“第 200/260 帧咖啡液网格存在、不重烘”）：全新打开 .blend 不烘焙，
  f200 / f260 咖啡液网格即存在（192 顶点，top_z 53.25 / 83.68 mm），scrub 到其它帧再回来几何逐位一致；
  FLUID 修改器 0、流体数据块 0、缺失路径 0、帧 1–432 覆盖（报告见 `verify/bake_report.txt`，13 项 PASS）。
- `01_project/scripts/bake_fluid.py` 是投标提到的烘焙入口：本版运行它只会确认“无需烘焙”并 exit 0（不会写出缓存）。

如需传统 Mantaflow 缓存版本可另行约定（本包交付以“零缓存、零重烘、跨机即开”为目标）。