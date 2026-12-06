# AI Market Monitor

独立的美股 AI 产业链看板前端，采用 Next.js 和 TypeScript。默认浅色，行情暂未接入，页面显示的“—”表示暂无数据。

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
- 页面已有个股行情数据接口和排序逻辑；指数、周期汇总、基准指数及更新时间还需要在选定数据源后接入数据处理流程。

股票代码、上市状态与公司行为尚未逐项核验。项目未绑定具体数据商。

网站： https://ai-market-dashboard-yurichen.vercel.app/

当前网站由构建后的静态页面发布，GitHub 仓库尚未与 Vercel 自动部署连接。
