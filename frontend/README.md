# 八卦推演前端

本目录是 React + Vite 客户端。首次启动请先看[项目运行说明](../README.zh-CN.md#运行)；从旧版本升级请见[版本差异与备份步骤](../docs/updates/2026-12-05.md)。

开发时在项目根目录启动后端，再在本目录执行：

```sh
npm ci
npm run dev
```

前端默认 <http://localhost:5173>，本地 API 默认 <http://127.0.0.1:8888>。使用自己的账号登录。模块路径由 [router.js](src/router.js) 管理；排盘、问答、典籍和个人档案共用同一登录边界。管理员界面与普通导航分开。

`npm test` 检查公共版交互约定，`npm run lint` 检查前端源码，`npm run build` 生成生产静态文件。生成的 `dist/` 和依赖不进入源码包。
