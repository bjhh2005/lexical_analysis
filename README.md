# Mini 语言词法分析器

一个基于 Python 实现的 Mini 语言词法分析器，支持：

- 从文件读取以 `#` 结束的源程序
- 删除注释与冗余空白，并保留原始位置映射
- 识别关键字、标识符、常数、运算符、界限符
- 输出单词属性字序列、单词表和错误报告

## 目录结构

```text
.
├─ data/                    # 词法规格数据
├─ src/mini_lexer/          # 词法分析器实现
├─ tests/fixtures/inputs/   # 测试输入
└─ tests/fixtures/expected/ # 测试期望
```

## Conda 环境

```powershell
conda env create -f environment.yml
conda activate mini-lexer
```

## 运行分析器

```powershell
python main.py --input tests/fixtures/inputs/valid_program.mini --output-dir outputs/valid
```

输出目录将包含：

- `token_sequence.txt`
- `lexical_errors.txt`
- `tables/keywords.txt`
- `tables/identifiers.txt`
- `tables/constants.txt`
- `tables/operators.txt`
- `tables/delimiters.txt`

## 运行测试

```powershell
python -m unittest discover -s tests -v
```

如果希望使用模块方式运行，也可以先执行：

```powershell
pip install -e .
python -m mini_lexer --input tests/fixtures/inputs/valid_program.mini --output-dir outputs/valid
```
