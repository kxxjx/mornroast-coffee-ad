# 02_assets — 模型 / 贴图 / 字体 / 环境资源说明

本项目的 3D 资产、材质与灯光环境**全部为程序化原创**，不依赖外部模型库、贴图库或 HDRI 文件。

| 子路径 | 内容 | 来源 / 许可 |
|---|---|---|
| `fonts/NotoSerifSC-SemiBold.otf` | 字体（机器铭牌 wordmark「MORNROAST」「ESPRESSO · MILANO」「93°C」「晨焙」等文字对象与片尾标题） | Google Fonts / notofonts/noto-cjk，**SIL OFL 1.1**，许可证全文 `fonts/OFL.txt`；已打包进 `01_project/coffee_ad.blend`（packed） |
| `fonts/OFL.txt` | 上述字体的 OFL 1.1 许可全文 | 随字体分发 |

## 没有外部文件的原因与替代方案

| 常规资产 | 本项目做法 |
|---|---|
| 咖啡机 / 手柄 / 杯子 / 场景模型 | 由 `01_project/scripts/cx_machine.py` 逐件程序化建模并命名（`M_*` 机器件、`SET_*` 布景、`RIG_Machine` 绑定） |
| 拉丝钢 / 胡桃木 / 黄铜 / 白瓷 / 咖啡液 / Crema / 蒸汽 | 由 `01_project/scripts/cx_materials.py` 构建为程序化节点材质（噪声、波纹、Voronoi、渐变、体积散射），共 28 个材质；**0 张位图贴图** |
| HDRI 环境 | 由 `01_project/scripts/cx_stage.py::build_world()` 生成 `WORLD_Mornroast` 程序化世界着色器（暖主高光 + 冷轮廓 + 条形高光 + 暗部渐变） |
| 影棚灯具 | 5 盏区域/聚光/太阳灯 + 3 只背景吊灯 + 3 块仅用于反射的发光柔光板（`04_LIGHTS` 集合） |
| 字体以外的任何文件 | 无 |

## 换机检查

`01_project/coffee_ad.blend` 已把唯一外部依赖（字体）打包进工程；`verify/verify_blend.py` 的 `missing_files == 0` 项可复核。换机后若需重建整个场景，直接运行：

```bash
blender --background --factory-startup --python 01_project/scripts/build.py -- --save-blend 01_project/coffee_ad.blend
```
（需要 Blender 5.3.x；脚本仅依赖 Blender 自带 Python 与 numpy。）