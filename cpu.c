#include "cpu_common.h"

/* 每个阶段通过 CPU 结构体中的暂存值传递数据。请补全以下六个阶段。 */

void fetch(CPU *cpu)
{
    /* 1. 取指地址越界检查：PC 超出内存 -> ADR */
    if (cpu->pc >= MEM_SIZE) {
        cpu->stat = ADR;
        return;
    }

    uint64_t byte0 = read_mem(cpu, cpu->pc, 1);
    if (cpu->stat != AOK) return;
    cpu->icode = (int)(byte0 >> 4);
    cpu->ifun = (int)(byte0 & 15);

    /* 2. 操作码合法性检查 */
    if (cpu->icode == I_HALT) {          /* halt -> HLT 停机 */
        cpu->stat = HLT;
        return;
    }
    if (cpu->icode > I_POPQ) {           /* 0xC ~ 0xF 非法 -> INS */
        cpu->stat = INS;
        return;
    }

    /* 3. 判断是否需要寄存器字节 / 8 字节常数 */
    int need_reg =
        cpu->icode == I_RRMOVQ || cpu->icode == I_IRMOVQ ||
        cpu->icode == I_RMMOVQ || cpu->icode == I_MRMOVQ ||
        cpu->icode == I_ALU || cpu->icode == I_PUSHQ || cpu->icode == I_POPQ;
    int need_valC =
        cpu->icode == I_IRMOVQ || cpu->icode == I_RMMOVQ ||
        cpu->icode == I_MRMOVQ || cpu->icode == I_JMP || cpu->icode == I_CALL;

    uint64_t pos = cpu->pc + 1;
    /* 4. 读寄存器指示符 */
    if (need_reg) {
        uint64_t byte = read_mem(cpu, pos, 1);
        if (cpu->stat != AOK) return;
        cpu->rA = (int)(byte >> 4);
        cpu->rB = (int)(byte & 15);
        pos += 1;
    }
    /* 5. 读 8 字节常数（小端） */
    if (need_valC) {
        cpu->valC = read_mem(cpu, pos, 8);
        if (cpu->stat != AOK) return;
        pos += 8;
    }
    /* 6. 下一条指令地址 */
    cpu->valP = pos;
}

void decode(CPU *cpu)
{
    /* 根据指令选择源寄存器，将读取的值写入 valA 和 valB。
       栈操作隐式使用 RSP，RNONE 对应的值为 0。 */
    int srcA = RNONE;
    int srcB = RNONE;
    int ic = cpu->icode;

    if (ic == I_RRMOVQ || ic == I_RMMOVQ || ic == I_ALU || ic == I_PUSHQ)
        srcA = cpu->rA;
    if (ic == I_RMMOVQ || ic == I_MRMOVQ || ic == I_ALU ||
        ic == I_PUSHQ || ic == I_POPQ)
        srcB = cpu->rB;
    /* 隐式使用 %rsp 的指令 */
    if (ic == I_PUSHQ || ic == I_POPQ || ic == I_CALL || ic == I_RET)
        srcB = RSP;
    if (ic == I_POPQ || ic == I_RET)      /* popq/ret 的访存地址来自旧 %rsp */
        srcA = RSP;

    cpu->valA = cpu->reg[srcA];           /* src = RNONE(15) 时读出 0 */
    cpu->valB = cpu->reg[srcB];
}

void execute(CPU *cpu)
{
    /* 选择 ALU 操作数并计算 valE。OPq 更新 ZF、SF、OF。
       条件传送和跳转使用 check_cond 计算 cnd。使用无符号运算实现 64 位回绕。 */
    uint64_t aluA = 0, aluB = 0;
    int ic = cpu->icode;

    cpu->valE = 0;
    cpu->cnd = 0;

    /* --- ALU 操作数选择 --- */
    if (ic == I_ALU) {                          /* OPq: 运算在寄存器之间 */
        aluA = cpu->valA;
        aluB = cpu->valB;
    } else if (ic == I_RMMOVQ || ic == I_MRMOVQ) { /* 访存: 有效地址 = valB + valC */
        aluB = cpu->valB;
        aluA = cpu->valC;
    } else if (ic == I_PUSHQ || ic == I_CALL) { /* 栈指针 -8 */
        aluB = cpu->valB;
        aluA = (uint64_t)(-8);
    } else if (ic == I_POPQ || ic == I_RET) {   /* 栈指针 +8 */
        aluB = cpu->valB;
        aluA = 8;
    } else if (ic == I_RRMOVQ) {                /* rrmovq: valE = 0 + valA */
        aluB = 0;
        aluA = cpu->valA;
    } else if (ic == I_IRMOVQ) {                /* irmovq: valE = 0 + valC */
        aluB = 0;
        aluA = cpu->valC;
    }

    /* --- ALU 运算 --- */
    if (ic == I_ALU) {
        uint64_t a = cpu->valA, b = cpu->valB, r;
        int64_t sa = (int64_t)a, sb = (int64_t)b;
        switch (cpu->ifun) {
        case 0: /* addq */
            r = a + b;
            cpu->of = (sa > 0 && sb > 0 && (int64_t)r < 0) ||
                      (sa < 0 && sb < 0 && (int64_t)r >= 0);
            break;
        case 1: /* subq: valB - valA */
            r = b - a;
            cpu->of = (sa < 0 && sb > 0 && (int64_t)r < 0) ||
                      (sa > 0 && sb < 0 && (int64_t)r > 0);
            break;
        case 2: /* andq */
            r = a & b;
            cpu->of = 0;
            break;
        default: /* xorq */
            r = a ^ b;
            cpu->of = 0;
            break;
        }
        cpu->valE = r;
        cpu->zf = (r == 0);
        cpu->sf = (int)(r >> 63);
    } else {
        cpu->valE = aluB + aluA;    /* uint64 自动按 2^64 回绕 */
    }

    /* --- 条件判断 (jXX / cmovXX / jmp / rrmovq 均按 ifun 判定) --- */
    if (ic == I_JMP || ic == I_RRMOVQ)
        cpu->cnd = check_cond(cpu, cpu->ifun);
}

void memory_stage(CPU *cpu)
{
    /* 根据指令访问内存。pushq 写入 valA，call 写入 valP。
       读取操作将结果写入 valM，使用 read_mem 和 write_mem 检查地址。 */
    int ic = cpu->icode;
    cpu->valM = 0;

    /* --- 写内存: 地址 = valE --- */
    if (ic == I_RMMOVQ) {
        write_mem(cpu, cpu->valE, 8, cpu->valA);
    } else if (ic == I_PUSHQ) {
        write_mem(cpu, cpu->valE, 8, cpu->valA);  /* 压入旧 %rsp 值 (valA) */
    } else if (ic == I_CALL) {
        write_mem(cpu, cpu->valE, 8, cpu->valP);  /* 压入返回地址 */
    }
    /* --- 读内存 --- */
    else if (ic == I_MRMOVQ) {
        cpu->valM = read_mem(cpu, cpu->valE, 8);
    } else if (ic == I_POPQ || ic == I_RET) {
        cpu->valM = read_mem(cpu, cpu->valA, 8);  /* 从旧 %rsp 指向处弹出 */
    }
    /* (越界时 read_mem/write_mem 已把 stat 置为 ADR, 写回阶段仍会执行) */
}

void write_back(CPU *cpu)
{
    /* 选择 dstE、dstM 并写入寄存器。
       若两者均为 RSP，valM 应覆盖 valE。 */
    int ic = cpu->icode;
    int dstE = RNONE, dstM = RNONE;

    /* --- dstE --- */
    if (ic == I_RRMOVQ || ic == I_IRMOVQ || ic == I_ALU)
        dstE = cpu->rB;
    else if (ic == I_PUSHQ || ic == I_POPQ || ic == I_CALL || ic == I_RET)
        dstE = RSP;
    /* cmovXX: 仅当条件成立才写回 (rrmovq 的 ifun=0 恒成立) */
    if (ic == I_RRMOVQ && !cpu->cnd)
        dstE = RNONE;

    /* --- dstM --- */
    if (ic == I_MRMOVQ || ic == I_POPQ)
        dstM = cpu->rA;
    /* 注意: ret 没有 dstM —— 返回地址只进入 PC (update_pc 取 valM) */

    if (dstE != RNONE)
        cpu->reg[dstE] = cpu->valE;
    /* valM 后写, 保证 popq %rsp 时内存值覆盖 valE (rsp+8) */
    if (dstM != RNONE)
        cpu->reg[dstM] = cpu->valM;
}

void update_pc(CPU *cpu)
{
    /* 按 call、条件跳转、ret 或顺序执行选择下一条指令的地址。 */
    if (cpu->icode == I_CALL) {
        cpu->pc = cpu->valC;                      /* 调用目标 */
    } else if (cpu->icode == I_JMP) {
        cpu->pc = cpu->cnd ? cpu->valC : cpu->valP;  /* 条件成立才跳 */
    } else if (cpu->icode == I_RET) {
        cpu->pc = cpu->valM;                      /* 弹栈得到的返回地址 */
    } else {
        cpu->pc = cpu->valP;                      /* 顺序执行 */
    }
}
