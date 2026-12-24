# Agent Note: Sunbird runs behind a workbench adapter

Status: implemented

[English](2026-11-03-sunbird-workbench-adapter.md) | 中文

## Problem

Sunbird OS 提供抖音采集、拆解、选题、复盘和发布能力，但它的非商业许可证、本地登录态和 Python 运行环境不能并入 MIT 许可的 Harness 进程。

## Decision

Harness 通过 HTTP 工具端点连接独立启动的 Sunbird 进程。Host 插件注册带命名空间的工具，并默认关闭发布能力。Client 插件在侧栏贡献一个全页工作台，嵌入 Sunbird 本地前端。认证、数据、平台自动化和许可证仍由 Sunbird 管理。

## Alternatives considered

**把 Sunbird 复制进本仓库。** 这会混合不兼容的许可证，并把两个项目的发布和依赖周期绑死。

**只提供外部链接。** 链接不能让模型调用 Sunbird 操作，内容流程也仍然游离在 Harness 工作区之外。

## Consequences

两个服务都必须运行。Sunbird 的认证页面保留在嵌入页面里；模型工具需要在私有 profile patch 中配置 bearer token。只有管理员明确启用后才注册发布工具，并继续服从常规工具权限策略。
