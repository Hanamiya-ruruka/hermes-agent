# local-mods — 圆桌本地魔改快照

本目录是 Hermes 桌面端/插件层**本地魔改**的版本化快照，不属于上游源码。升级 Hermes、重装机器或插件被自动更新覆盖后，从这里恢复。

- 基线：Hermes Agent **v1.1.1**（Home-MSI，git tag `4f19896848`，源码树零改动；桌面端由该树本地构建）。本快照首次提交时基线为 v1.0.7。
- 兼容性：2026-12-28 对 v1.1.1 逐项核对过插件 SDK 面（`@hermes/plugin-sdk` 导出、`CHAT_OVERLAY_AREA` / `CHAT_EMPTY_AREA` / `STATUSBAR_AREAS` / `PALETTE_AREA` / `ROUTES_AREA` / `SIDEBAR_NAV_AREA`、`host.state.focusedSessionProfile`、`window.hermesDesktop.desktopPluginsRoot()`，以及 classic-wordmark 依赖的核心 DOM 属性 `data-chat-landing`、`data-chat-empty-owned`、`.fit-text`）均未变化；升级后实测头像 / 空态大字 / 背景视频 / 状态栏 chip 全部正常。classic-wordmark 与 bg-video 依赖上游内部结构，**每次大版本升级后仍要人工验**。

## 内容

| 目录 | 运行位置 | 说明 |
|---|---|---|
| `desktop-plugins/hecate-avatar`<br>`vera-avatar` `atropos-avatar` `gemini-avatar` | `%LOCALAPPDATA%\hermes\desktop-plugins\<name>\` | 聊天区动态头像（`CHAT_OVERLAY_AREA`）。mp4 以 base64 内嵌在 `plugin.js`，单个 1.7–2.7 MB。按 `host.state.focusedSessionProfile` 匹配 profile。 |
| `desktop-plugins/bg-video` | 同上 | 全窗口背景视频 v14。不走 SDK 渲染，每 1.5 s 扫描 DOM、按几何比例用 `!important` 刷主区/侧栏背景；`bg-default.mp4` 为默认背景，设置页可改路径。 |
| `desktop-plugins/classic-wordmark` | 同上 | 恢复 2026-11-24 上游移除的旧版 "HERMES AGENT" 大字空态（`CHAT_EMPTY_AREA` + 核心内部属性）。方向与上游相反，升级后重点验。 |
| `desktop-plugins/deepseek-whale` | 同上 | 第三方 [bmtrnavsky/deepseek-whale](https://github.com/bmtrnavsky/deepseek-whale) v1.2.0（MIT），**未改动**。Python 半边未收录，可从 catalog 重装。 |
| `desktop-plugins/provider-usage` | 同上 | 第三方 [PhoeniXAbhisheK/hermes-plugin-provider-usage](https://github.com/PhoeniXAbhisheK/hermes-plugin-provider-usage) v0.4.4（MIT）的桌面半边，**含本地补丁 2、3**。 |
| `python-plugins/provider-usage/` | `%LOCALAPPDATA%\hermes\profiles\hecate\plugins\provider-usage\` | 同一插件的 Python 后端，**含本地补丁 1**（Z.AI 预付余额）。补丁明细与恢复步骤见其中 `LOCAL-PATCH.md`。 |

未收录：各头像插件的 `plugin.js.before-sticky.bak`（2026-12-26 的旧版，已由 git 历史取代）、`__pycache__`。

## 恢复

```powershell
# 桌面插件（以 hecate-avatar 为例，其余同理；目录要先存在）
copy local-mods\desktop-plugins\hecate-avatar\plugin.js "$env:LOCALAPPDATA\hermes\desktop-plugins\hecate-avatar\plugin.js"

# provider-usage 后端（整目录覆盖，保留目标里的 __pycache__ 无妨）
robocopy local-mods\python-plugins\provider-usage "$env:LOCALAPPDATA\hermes\profiles\hecate\plugins\provider-usage" /E

# 后端重载（触发插件重发现）
hermes plugins disable provider-usage; hermes plugins enable provider-usage
```

桌面插件从磁盘热加载：改完文件切回窗口即生效（v1.1.x 起轮询间隔 30 s）。

## 注意

- **provider-usage 的本地补丁会被 catalog 自动更新整目录覆盖**（已发生过一次，2026-12-15 后恢复）。插件自动更新（`plugins.auto_apply`）开着时，更新后要按 `LOCAL-PATCH.md` 重打，或先 `hermes -p hecate plugins auto-update off`。
- `bg-video` 的几何启发式（主区 ≥50% 宽且 ≥40% 高；侧栏 8–48% 宽且 ≥55% 高）没有选择器可依赖，上游若新增不透明面板可能被误染。
- 头像插件的 `top:56` / `left:12|22` 是按 v1.0.7 聊天区顶部 56 px 带写死的像素值；上游改头部高度会错位。
