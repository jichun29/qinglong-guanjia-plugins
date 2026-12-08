# 1.0.1

- 图标换成拼多多官方 logo，不再用「拼」字占位图。
  - 原图：`https://raw.githubusercontent.com/sunkolin/open-icon-repository/main/icon/拼多多.png`（1024×1024 RGBA，522,864 字节）
  - 处理后：等比缩到 128×128 + 调色板量化（96 色，保留透明），2,986 字节，`assets/icon.png`
  - `manifest.icon` 指向包内实际文件 `assets/icon.png`，宿主 `/api/wool/icon/<id>` 直接吐这张图
- 数据解析与 1.0.0 完全一致（水滴余额 / 浇水次数 / 签到结果，无有效数据账号隐藏并计数）。
