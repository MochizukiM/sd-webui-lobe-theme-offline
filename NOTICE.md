# NOTICE — 修改说明

本仓库是 [lobehub/sd-webui-lobe-theme](https://github.com/lobehub/sd-webui-lobe-theme) 的**非官方修改版**。

| 项目 | 内容 |
| --- | --- |
| 上游项目 | https://github.com/lobehub/sd-webui-lobe-theme |
| 本仓库名 | `sd-webui-lobe-theme-offline` —— 后缀 `offline` 仅描述特性（可离线加载），**不是**上游的版本分支或官方命名 |
| 基于版本 | v3.5.4（上游 commit `8a5861a3`） |
| 修改日期 | 2026-12-14 |
| 修改者 | [MochizukiM](https://github.com/MochizukiM) |
| 授权协议 | AGPL-3.0（与上游一致，见 [LICENSE](./LICENSE)） |

> 依据 AGPL-3.0 第 5(a) 条，此处显著声明本作品已被修改，并注明修改日期。
> 本项目与上游作者无隶属关系，不代表原作者立场。

---

## 一、为什么要改

上游版本在启动时会 `await` 一个**没有超时**的 GitHub API 请求（检查最新版本）：

```
GET https://api.github.com/repos/lobehub/sd-webui-lobe-theme/releases/latest
```

在无法访问该域名的网络环境下，请求一直不返回，store 的 `loading` 状态永远为 `true`，界面就会**永久卡在 LobeHub 加载画面**，主题无法加载。

此外，主题在渲染路径上还有若干外部请求（远程字体、favicon CDN、Logo 图床、状态徽章 iframe），每次打开页面都会发起。

## 二、改了什么

| # | 文件 | 改动 |
| --- | --- | --- |
| 1 | `src/store/action.ts` | `onLoadLatestVersion` 不再请求 GitHub，直接使用本地版本号 |
| 2 | `src/app/layout.tsx` | 未就绪时渲染 `null` 而非品牌加载画面；favicon 改为内联 data URI |
| 3 | `src/layouts/index.tsx` | 关闭 `enableWebfonts`（不再拉取远程字体 CSS） |
| 4 | `src/features/Footer/Brand.tsx` | 移除 `status.lobehub.com` 状态徽章 iframe |
| 5 | `javascript/main.js` | 上述改动同步到打包产物（该目录无 `node_modules`，无法重新构建，故直接修改产物）；Logo 图片内联为 data URI |
| 6 | `src/features/Header/Actions.tsx`、`src/features/Footer/data.tsx` | Civitai 按钮与页脚链接改指 `civitai.red` 镜像站（仅改变跳转目标，不涉及网络行为） |

改动后的效果：**启动阶段不再发起任何外部请求**，只保留本地 `/lobe/*` 接口。断网、被墙、纯内网环境下都能正常加载主题。

## 三、如何复现 / 重新应用

`localize/` 目录下是配套工具，用于在上游更新后重新施加这些改动：

| 文件 | 用途 |
| --- | --- |
| `localize/apply_localize.py` | 幂等补丁脚本，自动定位并修改打包产物 |
| `localize/audit_network.py` | 只读审计，扫描打包产物中所有外部请求 |
| `localize/手册.md` | 完整原理说明、逐条改法、结构变化时的应对策略 |

```bash
python localize/audit_network.py  "<扩展目录>"
python localize/apply_localize.py "<扩展目录>"
```

## 四、已知副作用

- 不再加载 HarmonyOS Sans 远程字体，中文回退到系统字体（Windows 上为微软雅黑），观感差异很小。
- 浏览器标签页 favicon 变为透明（原为 LobeHub 图标）。
- 设置面板中不再提示「有新版本」。

## 五、第三方组件

- 本仓库包含的第三方依赖（React、antd、antd-style、`@lobehub/ui`、zustand、i18next 等）遵循各自原有协议，完整清单见 `package.json`。
- 被打包产物内联的 Logo 图片来自 [`@lobehub/assets-logo`](https://www.npmjs.com/package/@lobehub/assets-logo)，该包以 **MIT** 协议发布（已核实 `license: MIT`）。
- 上述许可证仅涉及著作权，不涉及商标权。本仓库不以 LobeHub 名义发布，不使用其名称作为项目品牌。

## 六、免责

本修改版按「现状」提供，不附带任何担保。使用风险自负。

---

原始版权声明保留在 [LICENSE](./LICENSE) 中。本仓库整体仍以 **GNU Affero General Public License v3.0** 授权，任何再分发同样须遵循 AGPL-3.0。
