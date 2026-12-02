#include "cpu_common.h"

/* 每个阶段通过 CPU 结构体中的暂存值传递数据。请补全以下六个阶段。 */

void fetch(CPU *cpu)
{

    if (cpu->pc >= MEM_SIZE) {
        cpu->stat = ADR;
        return;
    }

    uint64_t byte0 = read_mem(cpu, cpu->pc, 1);
    if (cpu->stat != AOK) return;
    cpu->icode = (int)(byte0 >> 4);
    cpu->ifun = (int)(byte0 & 15);

    if (cpu->icode == I_HALT) {
        cpu->stat = HLT;
        return;
    }
    if (cpu->icode > I_POPQ) {
        cpu->stat = INS;
        return;
    }

    int need_reg =
        cpu->icode == I_RRMOVQ || cpu->icode == I_IRMOVQ ||
        cpu->icode == I_RMMOVQ || cpu->icode == I_MRMOVQ ||
        cpu->icode == I_ALU || cpu->icode == I_PUSHQ || cpu->icode == I_POPQ;
    int need_valC =
        cpu->icode == I_IRMOVQ || cpu->icode == I_RMMOVQ ||
        cpu->icode == I_MRMOVQ || cpu->icode == I_JMP || cpu->icode == I_CALL;

    uint64_t pos = cpu->pc + 1;

    if (need_reg) {
        uint64_t byte = read_mem(cpu, pos, 1);
        if (cpu->stat != AOK) return;
        cpu->rA = (int)(byte >> 4);
        cpu->rB = (int)(byte & 15);
        pos += 1;
    }

    if (need_valC) {
        cpu->valC = read_mem(cpu, pos, 8);
        if (cpu->stat != AOK) return;
        pos += 8;
    }

    cpu->valP = pos;
}

void decode(CPU *cpu)
{

    int srcA = RNONE;
    int srcB = RNONE;
    int ic = cpu->icode;

    if (ic == I_RRMOVQ || ic == I_RMMOVQ || ic == I_ALU || ic == I_PUSHQ)
        srcA = cpu->rA;
    if (ic == I_RMMOVQ || ic == I_MRMOVQ || ic == I_ALU ||
        ic == I_PUSHQ || ic == I_POPQ)
        srcB = cpu->rB;

    if (ic == I_PUSHQ || ic == I_POPQ || ic == I_CALL || ic == I_RET)
        srcB = RSP;
    if (ic == I_POPQ || ic == I_RET)
        srcA = RSP;

    cpu->valA = cpu->reg[srcA];
    cpu->valB = cpu->reg[srcB];
}

void execute(CPU *cpu)
{

    uint64_t aluA = 0, aluB = 0;
    int ic = cpu->icode;

    cpu->valE = 0;
    cpu->cnd = 0;

    if (ic == I_ALU) {
        aluA = cpu->valA;
        aluB = cpu->valB;
    } else if (ic == I_RMMOVQ || ic == I_MRMOVQ) {
        aluB = cpu->valB;
        aluA = cpu->valC;
    } else if (ic == I_PUSHQ || ic == I_CALL) {
        aluB = cpu->valB;
        aluA = (uint64_t)(-8);
    } else if (ic == I_POPQ || ic == I_RET) {
        aluB = cpu->valB;
        aluA = 8;
    } else if (ic == I_RRMOVQ) {
        aluB = 0;
        aluA = cpu->valA;
    } else if (ic == I_IRMOVQ) {
        aluB = 0;
        aluA = cpu->valC;
    }

    if (ic == I_ALU) {
        uint64_t a = cpu->valA, b = cpu->valB, r;
        int64_t sa = (int64_t)a, sb = (int64_t)b;
        switch (cpu->ifun) {
        case 0:
            r = a + b;
            cpu->of = (sa > 0 && sb > 0 && (int64_t)r < 0) ||
                      (sa < 0 && sb < 0 && (int64_t)r >= 0);
            break;
        case 1:
            r = b - a;
            cpu->of = (sa < 0 && sb > 0 && (int64_t)r < 0) ||
                      (sa > 0 && sb < 0 && (int64_t)r > 0);
            break;
        case 2:
            r = a & b;
            cpu->of = 0;
            break;
        default:
            r = a ^ b;
            cpu->of = 0;
            break;
        }
        cpu->valE = r;
        cpu->zf = (r == 0);
        cpu->sf = (int)(r >> 63);
    } else {
        cpu->valE = aluB + aluA;
    }

    if (ic == I_JMP || ic == I_RRMOVQ)
        cpu->cnd = check_cond(cpu, cpu->ifun);
}

void memory_stage(CPU *cpu)
{

    int ic = cpu->icode;
    cpu->valM = 0;

    if (ic == I_RMMOVQ) {
        write_mem(cpu, cpu->valE, 8, cpu->valA);
    } else if (ic == I_PUSHQ) {
        write_mem(cpu, cpu->valE, 8, cpu->valA);
    } else if (ic == I_CALL) {
        write_mem(cpu, cpu->valE, 8, cpu->valP);
    }

    else if (ic == I_MRMOVQ) {
        cpu->valM = read_mem(cpu, cpu->valE, 8);
    } else if (ic == I_POPQ || ic == I_RET) {
        cpu->valM = read_mem(cpu, cpu->valA, 8);
    }

}

void write_back(CPU *cpu)
{

    int ic = cpu->icode;
    int dstE = RNONE, dstM = RNONE;

    if (ic == I_RRMOVQ || ic == I_IRMOVQ || ic == I_ALU)
        dstE = cpu->rB;
    else if (ic == I_PUSHQ || ic == I_POPQ || ic == I_CALL || ic == I_RET)
        dstE = RSP;

    if (ic == I_RRMOVQ && !cpu->cnd)
        dstE = RNONE;

    if (ic == I_MRMOVQ || ic == I_POPQ)
        dstM = cpu->rA;

    if (dstE != RNONE)
        cpu->reg[dstE] = cpu->valE;

    if (dstM != RNONE)
        cpu->reg[dstM] = cpu->valM;
}

void update_pc(CPU *cpu)
{

    if (cpu->icode == I_CALL) {
        cpu->pc = cpu->valC;
    } else if (cpu->icode == I_JMP) {
        cpu->pc = cpu->cnd ? cpu->valC : cpu->valP;
    } else if (cpu->icode == I_RET) {
        cpu->pc = cpu->valM;
    } else {
        cpu->pc = cpu->valP;
    }
}
