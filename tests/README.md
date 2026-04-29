# 测试目录说明

当前测试目录分为两部分：

- `tests/test_lexer.py`
  端到端测试主文件
- `tests/fixtures/`
  存放输入样例和期望输出

后续如果项目继续扩大，建议再拆分为：

- `tests/unit/`
- `tests/integration/`

这样可以让“模块级测试”和“完整工作流测试”边界更清晰。

