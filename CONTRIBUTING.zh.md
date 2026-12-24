# 参与贡献

[English](CONTRIBUTING.md) | 中文

感谢你关注基于 DeepSeek Harness 与太阳鸟抖音插件构建的 **Sunbird Douyin Agent**（`deepseeek-douyin`）。

## 开发流程

1. 从 [niupTang/deepseeek-douyin](https://github.com/niupTang/deepseeek-douyin) 的 `main` 分支拉取并创建特性分支。
2. 初始化工作区与太阳鸟运行时：
   ```sh
   pnpm install
   pnpm run setup:super-agent
   ```
3. 提交代码前请先通过测试与类型检查：
   - Harness 抖音插件侧：
     ```sh
     pnpm exec vitest run packages/experimental/sunbird-workbench/tests/
     pnpm run typecheck
     ```
   - 太阳鸟 Python 后端侧：
     ```sh
     cd integrations/sunbird
     .venv/bin/python -m unittest discover -s tests -p "test_*.py"
     ```
4. 严禁提交本地账号 Cookie、SQLite 数据库、`.env` 文件、授权凭据或运行日志（本地数据统一保存在仓库外的 `~/.sunbird-super-agent`）。

## 反馈问题

- 请在 [niupTang/deepseeek-douyin](https://github.com/niupTang/deepseeek-douyin/issues) 提交 Issue，附上复现步骤、系统与 Node/Python 版本以及脱敏日志。
- 若属于上游 DeepSeek Harness 核心框架本身的问题，请参考 [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness)。
