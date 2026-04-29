# Mini 语言词法分析器

一个按照软件工程化方式组织的 Mini 语言词法分析项目。它既能完成课程实验要求，也尽量具备一个小型可维护工具应有的结构：配置独立、入口清晰、文档分层、测试可运行、输出与源码分离。

## 项目定位

这个仓库现在不只是“一个能跑的实验脚本”，而是一个分层明确的小型工程项目：

- `configs/` 负责语言规范配置
- `src/` 负责核心业务逻辑
- `scripts/` 负责开发与实验入口
- `docs/` 负责需求、架构和报告材料
- `examples/` 负责示例输入
- `tests/` 负责自动化验证

这样组织后，课程要求、实现代码、运行脚本、测试数据和实验材料不会再混在一起。

## 目录结构

```text
.
├─ configs/
│  └─ specs/                         # 语言规格配置
├─ docs/
│  ├─ architecture.md               # 架构设计说明
│  ├─ development.md                # 开发与运行说明
│  ├─ report/                       # 实验报告材料目录
│  └─ requirements/                 # 课程要求与需求文档
├─ examples/
│  └─ inputs/                       # 手动运行用示例程序
├─ outputs/                         # 本地分析产物（git ignored）
├─ scripts/                         # 面向开发者的命令入口
├─ src/
│  └─ mini_lexer/                   # 核心实现
├─ tests/
│  └─ fixtures/                     # 测试输入输出样例
├─ environment.yml
├─ main.py                          # 兼容性根入口
└─ pyproject.toml
```

## 工程分层

### 1. 配置层

位于 `configs/specs/`。

- `basic_mini_language_spec.json`
  基础版语言规范，覆盖实验最小要求
- `extended_mini_language_spec.json`
  扩展版语言规范，展示框架的兼容性和扩展性

这层的职责是定义“语言支持什么 token”，不负责分析流程。

### 2. 核心领域层

位于 `src/mini_lexer/`。

- `spec_loader.py`
  负责把 JSON 规格加载成不可变的语言对象
- `preprocessor.py`
  负责注释处理、空白压缩和位置映射
- `lexer.py`
  负责扫描 token、错误恢复和复杂字面量识别
- `symbol_table.py`
  负责标识符表、常量表、关键字表等统一管理
- `reporter.py`
  负责序列化输出
- `state_graph.py`
  负责根据规格生成状态图 DOT
- `paths.py`
  负责统一仓库级路径常量

### 3. 应用入口层

位于 `scripts/` 与 `main.py`。

- `scripts/run_lexer.py`
  运行词法分析
- `scripts/generate_state_graph.py`
  导出状态图 DOT
- `scripts/benchmark_lexer.py`
  运行简单性能基准
- `main.py`
  保留根目录兼容入口，方便直接执行

### 4. 文档与交付层

位于 `docs/`。

- `docs/requirements/实验要求.md`
  保存课程原始要求
- `docs/architecture.md`
  保存项目架构说明
- `docs/development.md`
  保存开发说明和常用命令
- `docs/report/`
  保存实验报告相关内容

## 为什么这样重组

这次重组的目标是让项目更符合一个优秀软件工程项目的管理习惯：

- 职责分离
  需求、配置、代码、脚本、测试、输出彼此分开
- 入口清晰
  人工运行、图生成、性能测试分别有单独入口
- 配置独立
  语言规则不和词法逻辑耦合
- 便于协作
  新同学进入项目时能快速知道每个目录做什么
- 便于交付
  课程文档与实现代码可以分别维护

## 当前支持的语言规范

### 基础版

适合实验最低要求：

- 关键字：`IF THEN ELSE END`
- 标识符
- 十进制整数、基础浮点数
- 算术运算、比较运算、赋值
- 基本界限符

### 扩展版

用于体现项目可扩展性：

- 更多关键字：`PROGRAM VAR BEGIN WHILE DO REPEAT UNTIL READ WRITE INT BOOL FOR TO STEP FUNC RETURN BREAK CONTINUE`
- 布尔常量：`true false`
- 复合赋值：`+= -= *= /=`
- 复杂常数：浮点、十六进制、八进制
- 字符串常量、字符常量
- 数组下标界限符：`[` `]`
- 嵌套块注释

## 核心设计原则

### 数据驱动

语言变化优先通过修改 `configs/specs/*.json` 完成，而不是直接改扫描器主体。

### 单一职责

每个模块只负责一类问题：加载规格、预处理、扫描、建表、输出、绘图彼此解耦。

### 可恢复错误处理

分析器不会因为第一个词法错误立刻退出，而是尽量继续扫描，输出完整错误列表。

### 兼顾课程与工程

既满足“实验报告需要说明设计过程”，也尽量让仓库结构接近真实工程项目。

## 已有工程化能力

- 多规格切换
- 自动化测试
- 示例输入目录
- DOT 状态图生成
- 性能基准脚本
- Git 忽略规则管理
- 根目录最小化

## 运行方式

### 1. 创建环境

```powershell
conda env create -f environment.yml
conda activate mini-lexer
pip install -e .[dev]
```

### 2. 运行词法分析

```powershell
python scripts/run_lexer.py --input examples/inputs/extended_program.mini --output-dir outputs/demo
```

或使用兼容入口：

```powershell
python main.py --input examples/inputs/extended_program.mini --output-dir outputs/demo
```

### 3. 切换到基础规格

```powershell
python scripts/run_lexer.py --input examples/inputs/valid_program.mini --spec configs/specs/basic_mini_language_spec.json --output-dir outputs/basic
```

### 4. 导出状态图

```powershell
python scripts/generate_state_graph.py --spec configs/specs/extended_mini_language_spec.json --output outputs/demo/state_graph.dot
```

### 5. 运行性能基准

```powershell
python scripts/benchmark_lexer.py --input examples/inputs/extended_program.mini --repeat 20
```

### 6. 运行测试

```powershell
python -m unittest discover -s tests -v
```

## 文档导航

- 项目架构说明：[docs/architecture.md](docs/architecture.md)
- 开发说明：[docs/development.md](docs/development.md)
- 实验要求：[docs/requirements/实验要求.md](<docs/requirements/实验要求.md>)
- 报告材料目录：[docs/report/README.md](docs/report/README.md)

## 后续建议

如果你想把这个仓库继续打磨到“课程项目里非常出彩”的程度，下一步最值得做的是：

1. 把 `tests/` 进一步拆分成 `unit/` 和 `integration/`
2. 增加 `CHANGELOG.md` 与发布记录
3. 补一份正式的“需求规格说明书”
4. 在 `docs/report/` 中生成可直接提交的实验报告正文
