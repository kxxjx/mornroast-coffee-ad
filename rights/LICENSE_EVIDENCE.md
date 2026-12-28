# 第三方素材许可证据（License Evidence）

本项目仅包含 **1 项** 第三方素材，其余全部为程序化原创（见 `THIRD_PARTY_BOM.csv`）。

## TP-001 · Noto Serif SC SemiBold（字体）

| 字段 | 值 |
|---|---|
| 文件 | `02_assets/fonts/NotoSerifSC-SemiBold.otf` |
| 字节数 | 11,771,476 |
| SHA-256 | `517d9736136b3b4e9aea742a7e1acda1922aea91a4425bd8db79281934055bf5` |
| 版权 | © 2017-2026 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'. Noto is a trademark of Google LLC. |
| 许可证 | **SIL Open Font License, Version 1.1** |
| 许可证全文 | `02_assets/fonts/OFL.txt`（4,301 bytes，SHA-256 `6a73f9541c2de74158c0e7cf6b0a58ef774f5a780bf191f2d7ec9cc53efe2bf2`）；官方文本：https://openfontlicense.org/open-font-license-official-text/ |
| 获取渠道 | Google Fonts 官方下载（https://fonts.google.com/noto/specimen/Noto+Serif+SC，2026-12-28 获取）；上游仓库 notofonts/noto-cjk（https://github.com/notofonts/noto-cjk） |
| 是否修改 | 否（原样 OTF）。仅在 Blender 中作为文字对象字体使用并打包进 `coffee_ad.blend`；字体的子集化/网格化属于在作品中的正常使用 |
| 授权要点 | OFL 1.1 允许免费使用、复制、合并、发布与再分发（包括商用与嵌入作品）；不得单独出售字体本身；再分发字体时须随附版权声明与本许可全文；若修改字体不得沿用保留字体名（本项目未修改） |
| 署名要求 | 保留版权声明与 OFL 许可文本即可；作品内无需可见署名。建议附注：`Noto Serif SC © Adobe / Google — SIL OFL 1.1` |
| 是否允许用于 AI 训练/评测 | OFL 1.1 未限制将字体用于任何目的；本项目按客户征集要求，同意将交付物（含嵌入字体）用于评审、展示、AI 模型训练与评测及改写加工 |

## 其他素材类别（均为空）

| 类别 | 数量 | 说明 |
|---|---|---|
| 第三方 3D 模型 | 0 | 全部由 `01_project/scripts/*.py` 生成 |
| 位图贴图 / 图集 | 0 | 材质 100% 程序化节点 |
| HDRI / 环境贴图 | 0 | `WORLD_Mornroast` 为程序化世界着色器 |
| 音频采样 / 音乐 / 音效库 | 0 | `06_audio/make_audio.py` 用 numpy 合成 |
| 视频素材 / 参考片段 | 0 | 全部由渲染帧构成 |
| 生成式 AI 图像/视频/音频模型输出 | 0 | 建模、渲染、音频均为确定性脚本与 Blender 渲染，不含第三方生成模型产物 |