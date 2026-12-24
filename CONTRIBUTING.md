# Contributing

English | [中文](CONTRIBUTING.zh.md)

Thank you for your interest in **Sunbird Douyin Agent** (`deepseeek-douyin`), built on DeepSeek Harness and the Sunbird Douyin plugin.

## Development Workflow

1. Fork or branch from `main` in [niupTang/deepseeek-douyin](https://github.com/niupTang/deepseeek-douyin).
2. Prepare the workspace and Sunbird runtime:
   ```sh
   pnpm install
   pnpm run setup:super-agent
   ```
3. Run tests before submitting changes:
   - Harness Douyin plugin:
     ```sh
     pnpm exec vitest run packages/experimental/sunbird-workbench/tests/
     pnpm run typecheck
     ```
   - Sunbird Python backend:
     ```sh
     cd integrations/sunbird
     .venv/bin/python -m unittest discover -s tests -p "test_*.py"
     ```
4. Never commit local cookies, SQLite databases, `.env` files, license credentials, or runtime logs (`~/.sunbird-super-agent` is kept outside the repository).

## Reporting Issues

- Open an issue in [niupTang/deepseeek-douyin](https://github.com/niupTang/deepseeek-douyin/issues) with reproduction steps, environment details (OS, Node/Python version), and redacted logs.
- For upstream DeepSeek Harness core issues, refer to [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness).
