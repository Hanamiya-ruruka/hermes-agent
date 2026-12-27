# LOCAL-PATCH.md — provider-usage 本地补丁（2026-12-15 恢复）

上游更新（catalog update）会整体覆盖本目录，以下补丁会丢失。更新后按本文恢复。
本次恢复基线：上游 v0.4.4（git c8d2c14）。改前备份：
`E:\Round Table\Work\hecate\backups\provider-usage-20261215-132514\`（含 SHA256SUMS）。

## 补丁 1：Z.AI 预付余额（dashboard/plugin_api.py）

- `fetch_zai()` 凭证顺序改为 `ZAI_USAGE_KEY` → `ZAI_API_KEY` → `GLM_API_KEY`。
  `ZAI_USAGE_KEY` 是仅供面板的只读副本（hecate profile `.env`），上游不认它。
- 本账号无 Coding Plan，quota/limit 端点报「当前用户不存在coding plan」；
  余额走 `_zai_balance_rows(key)`：
  - `GET {host}/api/biz/account/query-customer-account-report`，Bearer 头。
  - 主机顺序 `("https://open.bigmodel.cn", "CNY")`、`("https://api.z.ai", "USD")`；
    key 只在自己区域的主机应答，另一侧 401。
  - 形状 `{success, data:{availableBalance, frozenBalance, ...}}`；只取
    `availableBalance` 作 `Balance` 行（round 2 位），`frozenBalance>0` 追加
    `Frozen` 行。形状不符一律当「读不到」，绝不把猜到的数字当余额。
  - quota 异常先留存（`_RateLimited` 直接透传）；有窗口或有余额即 ok，
    两者皆空才报错（优先 payload 的 msg，其次 quota 异常文本）。
- 配套登记（缺一测试会红）：
  - `ALLOWED_HOSTS` 加 `"open.bigmodel.cn": {"plugin"}`；
  - README provider 表 Z.AI 行同步两个端点与三个键名（test_privacy 对表）；
  - `tests/test_privacy.py` 的 `CREDENTIAL_HOSTS["zai"]` 加 `open.bigmodel.cn`；
  - 回归测试 `tests/test_local_zai_balance.py`（7 条）。

## 补丁 2：人民币优先显示（desktop/plugin.js）

- `CUR_PRIORITY = ['CNY','JPY','EUR','USD']` + `moneyRank()` + `orderedMoney()`。
- `rowsOf()` 与 `quotaEntries()` 的 money 行改用 `orderedMoney(p)` 排序。
  状态栏 tie-break 取第一行，排序后 CNY 自然胜出；面板行序同步。
- 起因：DeepSeek `/user/balance` 同返 CNY/USD 两行且接口顺序会变
  （2026-12-15 实测 USD 在前），无 used_pct 时旧逻辑显示 `$0.92`。
- 有 used_pct 的行（如 Key cap）仍按使用率竞争，不改上游语义。

## 补丁 3：Codex 状态栏默认 5h（desktop/plugin.js）

- `barQuotaKey()` 在显式选择之后、自动挑选之前：`p.id === 'openai-codex'`
  且存在 key 为 `'5h'` 的行时直接返回它（weekly 使用率通常更高会抢自动位）。
- 用户在面板里点选的显式 choice 仍然优先。

## 恢复步骤（更新后）

1. 后端：按补丁 1 改 `dashboard/plugin_api.py`（可从
   `backups/hermes-preupdate-1.0_20261209_200404/payload/plugins/provider-usage/`
   取旧实现参考，注意适配当期 helper：`_window/_iso_from_ms/_ProviderError(secret=)`）。
2. 前端：按补丁 2/3 改 `desktop/plugin.js`，然后
   `cp desktop/plugin.js "$LOCALAPPDATA/hermes/desktop-plugins/provider-usage/plugin.js"`。
   前端热重载（面板右上角 updated 时间变化即生效）。
3. 验证：
   - `HERMES_HOME=<hecate profile> python -c "...fetch_zai()"` 出 money CNY 行；
   - `python -m unittest discover -s tests -q`：除 Windows 预存失败
     （history_field 权限、schema timeout、env_history 计时抖动）外全过；
   - node 单测 barQuotaKey：deepseek→CNY、codex→5h、显式 choice 优先。
4. 重载生效：`hermes plugins disable provider-usage && hermes plugins enable provider-usage`
   （触发运行中 gateway/dashboard 的插件重发现与 remount），或重启桌面。

## 安全规则（沿用）

凭据只读：不写入、不刷新 token、不读 os.environ；响应与日志永不含 key；
余额端点形状不符一律当「读不到」。
