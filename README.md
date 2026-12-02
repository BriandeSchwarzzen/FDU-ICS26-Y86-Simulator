# Y86-64 Simulator (C 框架)

## 简介

本项目实现一个 Y86-64 指令集 CPU 模拟器（软件层面的顺序执行处理器）。`cpu_common.h/c` 已搭建好解析器、内存访问、主循环和 JSON 输出；六个执行阶段（fetch / decode / execute / memory / write_back / update_pc）的核心数据通路逻辑在 `cpu.c` 中实现。

```bash
.
├─ test/           # 测试指令文件 (.yo 机器码文件)
├─ answer/         # 指令执行的标准结果快照 (.json)
├─ test.py         # 自动化评测脚本：运行模拟器 + 严格比对结果
├─ cpu.c           # 六阶段实现（本仓库核心代码）
├─ cpu_common.h    # CPU 结构体、寄存器/指令枚举、函数声明
├─ cpu_common.c    # 内存访问 read_mem/write_mem、check_cond、解析器、主循环、JSON 输出
├─ demo.html       # 汇报演示用：asum.yo 源码与等价 Python 对照页
└─ assets/         # 汇报演示文稿
```

## 实现说明

- 12 类指令（icode 0~B）全覆盖：halt / nop / rrmovq / cmovXX / irmovq / rmmovq / mrmovq / OPq / jXX / call / ret / pushq / popq
- 顺序执行六阶段状态机：每周期按 fetch → decode → execute → memory → write_back → update_pc 执行一条指令，每周期记录一次状态快照（CC / MEM / PC / REG / STAT）
- 栈语义：`pushq %rsp` 压入旧栈指针值；`popq %rsp` 时内存读出的值覆盖递增后的 %rsp（write_back 先写 valE 再写 valM）
- 异常处理：非法指令 → INS；取指 / 访存越界 → ADR（非法读返回 0、非法写静默拦截）；memory 阶段触发 ADR 后 write_back 仍执行

## 构建与测试

需要 C 编译器、make、Python 3。在仓库根目录运行：

```sh
make
make test
```

（Windows 下可手动编译：`gcc -std=c11 -Wall -Wextra -Wpedantic -Werror -O2 -o cpu.exe cpu.c cpu_common.c`，测试：`python test.py --bin "./cpu.exe"`）

单个程序演示：

```sh
./cpu < test/asum.yo      # Windows: cpu.exe < test/asum.yo
```

## 测试结果

全部 21 个官方测试用例通过（60/60 基础分）。
