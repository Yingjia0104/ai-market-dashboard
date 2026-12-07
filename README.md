# AI Market Monitor

独立的美股 AI 产业链看板，采用 Next.js 和 TypeScript。页面默认浅色，使用手动生成的静态行情快照；“—”表示对应数据缺失或尚未通过核验。

## 本地预览

直接用浏览器打开 `preview.html`。请将 `preview.js` 与 `app/globals.css` 保留在原有相对位置。

开发环境：

```bash
npm install
npm run dev
```

在终端提供的地址打开页面。`npm run build` 检查并生成静态页面；`npm test` 验证股票池去重、市值加权计算及排序。更改前端源文件后，可以运行 `npm run preview:build` 重新生成独立预览。

## 配置与数据

- `lib/universe.ts` 保存 5 个一级板块、25 个细分板块及用户确认的股票池；数量和跨板块归属均由配置计算。
- `lib/provider.ts` 定义独立于供应商的行情接口，默认实现返回空数据；`lib/sort.ts` 管理行情排序和缺失值。
- `lib/index-engine.ts` 提供按上一交易日市值计算每日收益、复利和上涨占比的基础函数。指数按完整覆盖计算：如果当日任何成分股缺少计算所需的数据，指数结果为空，而不是默认为零或擅自调整权重。价格需按拆股调整，但不能包含股息收益。历史成分、公司行为、ADR 及真实数据质量需要在选定数据源后核验。
- `lib/snapshot.ts` 以统一交易日历计算个股周期收益、市场宽度及基准指数收益，并将可用结果写入静态页面。当前页面不计算或展示自建加权收益率。

本次快照使用 Massive 日线和证券资料；FMP 仅作样本验证。股票代码、上市状态与公司行为需要持续核验，数据采集与页面展示相互独立。

网站： https://ai-market-dashboard-yurichen.vercel.app/

当前网站由构建后的静态页面发布，GitHub 仓库尚未与 Vercel 自动部署连接。

## 手动行情快照

行情由一次性采集生成静态快照，网页载入、筛选和排序均不调用外部行情接口。项目不包含定时更新任务。页面中“—”代表数据不足或股票已停止交易。

本地采集脚本从进程环境变量 `MASSIVE_API_KEY` 和 `FMP_API_KEY` 读取密钥；请用本地安全方式设置，勿将密钥写入源代码。脚本将原始响应、标准化数据、报告和计算结果保存在分别标记数据商的本地目录；这些目录不提交 Git。只有用于页面展示的 `data/snapshot.json` 会进入前端，发布前应确认数据展示授权。公开仓库中的快照和预览包为不含行情的空模板，实际看板快照由本地生成并单独发布。

按需手动执行：

```bash
python3 scripts/fetch_snapshot.py grouped --as-of 2026-12-04
python3 scripts/fetch_snapshot.py boundary --as-of 2026-12-04
python3 scripts/fetch_snapshot.py benchmarks --as-of 2026-12-04
python3 scripts/fetch_snapshot.py history --as-of 2026-12-04
python3 scripts/fetch_snapshot.py reference --as-of 2026-12-04
python3 scripts/fetch_snapshot.py retry-transient --as-of 2026-12-04
python3 scripts/normalize_snapshot.py --as-of 2026-12-04
npm run snapshot:calculate -- 2026-12-04
python3 scripts/report_snapshot.py --as-of 2026-12-04
npm test
npm run build
```

日期应换成实际需要的最近完整美股交易日。采集脚本复用成功缓存，Massive 请求间隔至少 12.5 秒；如果遇到限流响应会停止。采集前先确认账户权限、历史市值方法及适用授权；FMP 保持样本验证，不自动加入主数据。供应商原始数据及报告不纳入公开仓库。
