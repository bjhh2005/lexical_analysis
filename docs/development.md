# 开发说明

## 推荐工作流

1. 创建 Conda 环境
2. 安装可编辑包
3. 运行测试
4. 用示例输入验证输出

## 常用命令

```powershell
conda env create -f environment.yml
conda activate mini-lexer
pip install -e .[dev]
python -m unittest discover -s tests -v
python scripts/run_lexer.py --input examples/inputs/extended_program.mini --output-dir outputs/demo
python scripts/generate_state_graph.py --spec configs/specs/extended_mini_language_spec.json --output outputs/demo/state_graph.dot
python scripts/benchmark_lexer.py --input examples/inputs/extended_program.mini --repeat 20
```

## 目录约定

- `outputs/`
  本地生成结果，不纳入版本控制
- `.test_output/`
  测试临时产物，不纳入版本控制
- `docs/report/`
  实验报告材料和截图说明

