# 青龙管家 · 羊毛插件仓库

给「青龙管家」的羊毛面板控制台用的插件源。仓库里只有 `index.json` 与插件包，不含任何账号、日志或内网地址。

## 仓库结构

```
index.json                             # 插件索引（面板商店读这个）
dist/<id>-<ver>.zip                    # 插件包（zip）
dist/<id>-<ver>.zip.b64                # 同一份 zip 的 base64 文本（给只能写文本的静态主机用）
plugins/<id>/meta.json                 # 商店展示信息（名称/简介/分类/更新日志）
plugins/<id>/<ver>/manifest.json       # 插件清单（列表里进包）
plugins/<id>/<ver>/view/index.html     # 沙箱视图（列表里进包）
plugins/<id>/<ver>/changelog.md        # 版本说明（进包）
tools/build.py                         # 打包 + 生成 index.json
```

重建索引与包：

```bash
python3 tools/build.py        # 生成 dist/ 与 index.json
python3 tools/build.py --check
```

## 插件包格式

zip 根目录必须是 `manifest.json`，其余文件按 `manifest.entry` 指向的视图页面组织。

```json
{
  "id": "xijiu",
  "name": "习酒·酒谷之旅",
  "version": "1.0.0",
  "minAppVersion": "1.0.23",
  "description": "一句话说明",
  "author": "无名氏",
  "icon": "酒",
  "category": "农场",
  "entry": "view/index.html",
  "changelog": "本版说明",
  "dataProvider": {
    "provider": "task-log",
    "script": "目录/脚本.js",
    "timezone": "Asia/Shanghai",
    "rules": {
      "accountStart": "正则",
      "harvest": "正则",
      "plant": "正则",
      "brewMonth": "正则",
      "runSummary": "正则",
      "runSummaryBrew": "正则",
      "reportTotal": "正则",
      "reportAccount": "正则",
      "reportBrew": "正则",
      "brewing": "正则",
      "runError": "正则"
    }
  }
}
```

- `dataProvider.provider` 目前只有 `task-log`：宿主按 `script` 找到青龙任务，读这些任务的日志，再用 `rules` 里的正则解析。**插件自身不执行任何代码**。
- 视图 `entry` 在 `iframe sandbox="allow-scripts"` 里渲染，CSP 禁止网络请求；宿主只通过 `postMessage` 下发脱敏后的统计。
- 索引里每个版本都要有 `sha256`；面板下载后先校验再解压。

## 索引格式

```json
{
  "schema": 1,
  "updated": "2026-12-07 22:48",
  "plugins": [
    {
      "id": "xijiu",
      "name": "习酒·酒谷之旅",
      "summary": "一句话简介",
      "author": "无名氏",
      "category": "农场",
      "official": true,
      "adapts": "目录/脚本.js",
      "minAppVersion": "1.0.23",
      "versions": [
        {"version": "1.0.0", "url": "dist/xijiu-1.0.0.zip.b64",
         "sha256": "…", "size": 4714, "encoding": "base64", "changelog": "…"}
      ]
    }
  ]
}
```

`encoding` 为 `base64` 时，面板会先把文件解码再校验 `sha256`（`sha256` 针对解码后的 zip 字节）。

## 使用

在青龙管家「羊毛面板 → 插件商店 → 源设置」里填本仓库的公网地址即可，例如：

```
https://cdn.jsdelivr.net/gh/jichun29/qinglong-guanjia-plugins@main/
```

## 声明

插件仅用于读取你自己任务日志里的统计数字并展示，不修改任何任务、脚本、变量或日志。

## 图标规范（强制）

1. 必须用**官方或图标库的真实图**（品牌官方 App 图标 / 公开图标库同款），禁止文字、字母、emoji 占位，禁止自己重绘。
2. 图标文件随插件包分发，放 `plugins/<id>/<ver>/assets/icon.png`；`manifest.json` 的 `icon` 写包内实际路径（`"icon": "assets/icon.png"`），`plugins/<id>/meta.json` 与 `index.json` 条目保持同一个值。
3. 按小尺寸压缩：卡片只显示 28–44 px，等比缩到 128×128（或 ≤96）后量化/无损压缩，保留透明通道、不裁主体；压缩前后字节数写进 `changelog.md`。
4. 彩色 logo 不放 `icon.dark.png`（宿主会回落到同一张）；只有深色字标才补深色版。
5. 发布前自检：`unzip -l dist/<id>-<ver>.zip | grep assets/icon` 必须在包里，且 `curl -s -o /dev/null -w '%{http_code}\n' <管家>/api/wool/icon/<id>` 返 200。
