# -*- coding: utf-8 -*-
"""生成 Y86-64 Simulator 汇报演示文稿
风格：复旦风（每页校徽水印背景）、黑白极简、16:9、大字号短要点、无配图全表格
内容按 pj信息汇总笔记 + 8 份现场转录重构：
  ① 6 组分类逐条"是什么+如何实现"  ② 印象深刻只讲弹栈一个
  ③ demo 用 asum.yo（求和，非绝对值求和）  ④ 六阶段按"每行代码"风格
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

BLACK = RGBColor(0x11, 0x11, 0x11)
DGRAY = RGBColor(0x55, 0x55, 0x55)
GRAY  = RGBColor(0x99, 0x99, 0x99)
LGRAY = RGBColor(0xEC, 0xEC, 0xEC)
MGRAY = RGBColor(0xD0, 0xD0, 0xD0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = 'Microsoft YaHei'
MONO = 'Consolas'

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

def _set_run(run, text, size, bold=False, color=BLACK, font=FONT, italic=False):
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name = font
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn('a:ea'))
    if ea is None:
        ea = rPr.makeelement(qn('a:ea'), {})
        rPr.append(ea)
    ea.set('typeface', font)

def new_slide():
    s = prs.slides.add_slide(BLANK)
    # 复旦校徽水印：作为每页第一个元素（背景层）
    s.shapes.add_picture('assets/fdu_watermark.png',
                         Inches((13.333 - 3.9) / 2), Inches((7.5 - 3.9) / 2),
                         width=Inches(3.9))
    return s

def add_text(slide, l, t, w, h, lines, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    first = True
    for line in lines:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align
        p.space_after = Pt(6)
        if isinstance(line, tuple):
            line = [line]
        for tup in line:
            txt, size, bold, color = tup[:4]
            font = tup[4] if len(tup) > 4 else FONT
            r = p.add_run()
            _set_run(r, txt, size, bold, color, font)
    return tb

def add_box(slide, l, t, w, h, fill=WHITE, line_color=BLACK, line_w=1.2):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                Inches(l), Inches(t), Inches(w), Inches(h))
    sh.adjustments[0] = 0.08
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.color.rgb = line_color
    sh.line.width = Pt(line_w)
    sh.shadow.inherit = False
    return sh

def add_arrow(slide, l, t, w, h):
    sh = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW,
                                Inches(l), Inches(t), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = BLACK
    sh.line.fill.background()
    sh.shadow.inherit = False
    return sh

def add_title(slide, text, num=None):
    add_text(slide, 0.55, 0.32, 12.2, 0.8, [(text, 28, True, BLACK)])
    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                                Inches(0.55), Inches(1.12), Inches(12.23), Pt(2.2))
    ln.fill.solid(); ln.fill.fore_color.rgb = BLACK
    ln.line.fill.background(); ln.shadow.inherit = False
    if num is not None:
        add_text(slide, 12.35, 0.40, 0.8, 0.6, [(num, 15, False, GRAY)], align=PP_ALIGN.RIGHT)

def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text

def bullets(slide, items, l=0.85, t=1.4, w=11.6, h=5.7, size=17, gap=9):
    tb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    first = True
    for it in items:
        if isinstance(it, tuple):
            main, subs = it
        else:
            main, subs = it, []
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(gap)
        r = p.add_run(); _set_run(r, '■  ' + main, size, True, BLACK)
        for s_ in subs:
            sp = tf.add_paragraph()
            sp.space_after = Pt(gap - 4)
            sr = sp.add_run(); _set_run(sr, '      ' + s_, size - 2, False, DGRAY)
    return tb

def add_table(slide, data, l, t, w, col_ratios, font_size=12, header_fs=None,
              row_h=0.34, header_fill=LGRAY, align_first_left=True, mono_cols=()):
    """data[0] = 表头; 后续为行。返回 table 图形对象"""
    rows, cols = len(data), len(data[0])
    gf = slide.shapes.add_table(rows, cols, Inches(l), Inches(t), Inches(w),
                                Inches(row_h * rows))
    tbl = gf.table
    tbl.first_row = False
    tbl.horz_banding = False
    for ci, ratio in enumerate(col_ratios):
        tbl.columns[ci].width = Emu(int(Inches(w) * ratio))
    for ri in range(rows):
        tbl.rows[ri].height = Emu(int(Inches(row_h)))
        for ci in range(cols):
            cell = tbl.cell(ri, ci)
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = header_fill if ri == 0 else WHITE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if (align_first_left and ci == 0) or ri == 0 else PP_ALIGN.LEFT
            r = p.add_run()
            fs = header_fs or font_size
            _set_run(r, str(data[ri][ci]), fs, ri == 0,
                     BLACK if ci != 0 or ri != 0 else BLACK,
                     MONO if ci in mono_cols else FONT)
    return gf

# ============================================================
# 1. 封面
# ============================================================
s = new_slide()
add_text(s, 0.85, 2.1, 11.6, 1.2, [('Y86-64 CPU 模拟器', 46, True, BLACK)])
add_text(s, 0.85, 3.2, 11.6, 0.7, [('顺序执行 · 六阶段数据通路 · C 实现', 21, False, DGRAY)])
add_text(s, 0.85, 4.2, 11.6, 0.6, [('计算机系统基础（ICS）课程项目汇报', 17, False, GRAY)])
add_text(s, 0.85, 5.5, 11.6, 0.6, [('姓名：____________    学号：____________    班级：AIE210006', 17, False, BLACK)])
add_text(s, 0.85, 6.35, 11.6, 0.5, [('2026 年 12 月', 13, False, GRAY)])
add_notes(s, '开场一句话：我用 C 实现了 Y86-64 顺序执行 CPU 模拟器，21 个官方测试全部通过。汇报四部分：指令分类、印象深刻之处、求和程序演示、六阶段源码。')

# ============================================================
# 2. 汇报路线
# ============================================================
s = new_slide()
add_title(s, '汇报路线', '2')
add_box(s, 0.85, 1.6, 2.85, 1.9, fill=LGRAY)
add_text(s, 0.95, 1.78, 2.65, 1.6, [
    [('① 指令分类', 16, True, BLACK)],
    [('6 组 12 类：是什么+如何实现', 13, False, DGRAY)],
    [('约 2.5 分钟', 13, False, GRAY)],
])
add_box(s, 3.95, 1.6, 2.85, 1.9, fill=LGRAY)
add_text(s, 4.05, 1.78, 2.65, 1.6, [
    [('② 印象深刻之处', 16, True, BLACK)],
    [('弹栈：写回两行的顺序', 13, False, DGRAY)],
    [('约 1 分钟', 13, False, GRAY)],
])
add_box(s, 7.05, 1.6, 2.85, 1.9, fill=LGRAY)
add_text(s, 7.15, 1.78, 2.65, 1.6, [
    [('③ 现场演示', 16, True, BLACK)],
    [('asum.yo 求和 + 对照网页', 13, False, DGRAY)],
    [('约 1.5 分钟', 13, False, GRAY)],
])
add_box(s, 10.15, 1.6, 2.6, 1.9, fill=LGRAY)
add_text(s, 10.25, 1.78, 2.4, 1.6, [
    [('④ 源码细讲', 16, True, BLACK)],
    [('六阶段任选其一，逐行讲', 13, False, DGRAY)],
    [('约 1.5 分钟', 13, False, GRAY)],
])
add_text(s, 0.85, 4.2, 11.6, 2.0, [
    [('全部 21 个官方测试用例通过（60/60）', 16, False, BLACK)],
    [('演示环境：demo.html 对照网页 + 终端 cpu.exe < test/asum.yo', 14, False, DGRAY, MONO)],
], align=PP_ALIGN.CENTER)
add_notes(s, '一句话预告。时间公式化：前面三部分紧凑讲，把时间留给第四部分（助教随机选阶段）。')

# ============================================================
# 3. 12 类指令 → 6 组
# ============================================================
s = new_slide()
add_title(s, '12 类指令：按用途分 6 组', '3')
add_text(s, 0.85, 1.28, 11.6, 0.45, [
    [('每条指令 1 字节操作码 = icode(高4位，0~B 共 12 类) + ifun(低4位，同类内选操作)', 15, False, DGRAY)],
])
data = [
    ('组', '指令', '一句话'),
    ('① 机器控制', 'halt / nop', '停机 / 空操作'),
    ('② 数据传送', 'rrmovq / cmovXX / irmovq / rmmovq / mrmovq', '寄存器⇄寄存器、立即数、寄存器⇄内存'),
    ('③ 算术与逻辑', 'OPq：addq / subq / andq / xorq', '两条数运算 + 更新条件码'),
    ('④ 跳转', 'jXX：jmp / jle / jl / je / jne / jge / jg', '按条件决定 PC 去向'),
    ('⑤ 压栈出栈', 'pushq / popq', '隐式操作 %rsp 的栈顶'),
    ('⑥ 函数调用与返回', 'call / ret', '压入/弹出返回地址，实现函数嵌套'),
]
add_table(s, data, 0.85, 1.85, 11.6, (0.22, 0.44, 0.34), font_size=13, row_h=0.57)
add_text(s, 0.85, 6.55, 11.6, 0.7, [
    [('分组依据：数据走的路径相同 → 归一组；ifun 只在同类内选"具体做哪种操作"', 14, False, DGRAY)],
])
add_notes(s, '讲"为什么这样分"：不是随便分的——同一组的指令在六阶段里走的路一样（读同样的寄存器、过同样的工序），只是最后动作不同。ifun 的例子：OPq 的 ifun 0-3 对应加减与异或，jXX 的 ifun 0-6 对应七种跳转条件。')

# ============================================================
# 4. ①机器控制 + ②数据传送
# ============================================================
s = new_slide()
add_title(s, '①机器控制 ②数据传送：是什么 · 如何实现', '4')
data = [
    ('指令', '是什么', '六阶段里的实现'),
    ('halt', '停机：程序正常结束', 'fetch 认出 icode=0 → STAT=HLT 立即返回；后五阶段全跳过，PC 不动'),
    ('nop', '空操作', '六阶段照走但全空转；update_pc: PC = valP，前进一步'),
    ('rrmovq rA,rB', '把 rA 的值复制到 rB', 'decode 读 valA=REG[rA] → execute: valE=valA → write_back: REG[rB]=valE'),
    ('cmovXX rA,rB', '条件成立才复制', '路径同 rrmovq；execute 多算 Cnd=check_cond(ifun)；Cnd 为假则 write_back 不写'),
    ('irmovq V,rB', '把常数 V 装进 rB', 'fetch 直接读出 8 字节常数 valC → execute: valE=valC → write_back: REG[rB]=valE（不过 memory，路径最短）'),
    ('rmmovq rA,D(rB)', '寄存器存进内存', 'execute 算有效地址 valE=REG[rB]+valC → memory 把 valA 写入内存[valE] → 不写回寄存器'),
    ('mrmovq D(rB),rA', '内存读进寄存器', 'execute 算地址 valE → memory 读内存[valE]→valM → write_back: REG[rA]=valM'),
]
add_table(s, data, 0.85, 1.35, 11.6, (0.22, 0.24, 0.54), font_size=11.5, row_h=0.68)
add_notes(s, '按"是什么+如何实现"逐条过，用大白话：数据从哪来（decode 读寄存器/fetch 读常数）、经哪道工序（execute 算 valE / memory 读 valM）、到哪去（write_back 写哪个寄存器）。rmmovq/mrmovq 强调：地址=基址寄存器+偏移，两条指令地址算法完全一样，差别只在 memory 阶段一个写一个读。')

# ============================================================
# 5. ③算术逻辑 + ④跳转
# ============================================================
s = new_slide()
add_title(s, '③算术逻辑 ④跳转：是什么 · 如何实现', '5')
data = [
    ('指令', '是什么', '六阶段里的实现'),
    ('OPq rA,rB', '加减与或运算', 'decode 读 valA/valB → execute 按 ifun 算 valE；同时更新 ZF/SF/OF —— OPq 是唯一改条件码的指令 → write_back: REG[rB]=valE'),
    ('jXX Dest', '按条件跳转', 'fetch 同时准备好两个候选地址：valC=目标、valP=顺序下一条 → execute: Cnd=check_cond(ifun) → update_pc: PC = Cnd ? valC : valP'),
]
add_table(s, data, 0.85, 1.5, 11.6, (0.18, 0.22, 0.60), font_size=12.5, row_h=0.75)
bullets(s, [
    ('条件码 = 上次运算留下的"痕迹"，由 OPq 写、由 jXX/cmovXX 读', ['ZF：结果是否为 0；SF：符号位；OF：带符号溢出（补码判定）']),
    ('两个关键认识', ['jXX 在 execute 只"算"跳不跳，真正改 PC 在 update_pc —— 候选地址与更新 PC 是两个时刻', '条件码只有三个 bit，六种跳转条件是它们的布尔组合（check_cond 完成）']),
], t=3.95, h=3.4, size=15.5, gap=9)
add_notes(s, '金句："OPq 是 12 类指令里唯一能更新条件码的。" 跳转讲"两个时刻"：fetch 算出 valC/valP 只是候选，update_pc 才二选一。如果助教问 check_cond：它是模板预写的辅助函数，把 ZF/SF/OF 组合成 6 种条件（le/l/e/ne/ge/g），定义在 cpu.py 顶部。')

# ============================================================
# 6. ⑤压栈出栈 + ⑥函数调用与返回
# ============================================================
s = new_slide()
add_title(s, '⑤压栈出栈 ⑥调用与返回：是什么 · 如何实现', '6')
data = [
    ('指令', '是什么', '六阶段里的实现'),
    ('pushq rA', '把 rA 压入栈顶', 'decode 读旧 %rsp 和 valA → execute: valE=%rsp−8 → memory 把 valA 写入[valE] → write_back: %rsp=valE'),
    ('popq rA', '弹出栈顶到 rA', 'decode 记住旧 %rsp(valA) → execute: valE=%rsp+8 → memory 读[valA]→valM → write_back: 先 %rsp=valE 再 REG[rA]=valM'),
    ('call Dest', '调用函数', '= push + 跳转：execute: valE=%rsp−8 → memory 压入返回地址 valP → write_back: %rsp=valE → update_pc: PC=valC'),
    ('ret', '函数返回', 'memory 读[旧%rsp]→valM（返回地址）→ write_back: %rsp=valE(%rsp+8) → update_pc: PC=valM'),
]
add_table(s, data, 0.85, 1.4, 11.6, (0.18, 0.20, 0.62), font_size=12, row_h=0.72)
bullets(s, [
    ('这四条指令隐式操作 %rsp —— decode 里 srcA/srcB 由 icode 直接指定，不看寄存器指示符字节', []),
    ('栈 = 内存数组里一块向低地址生长的区域，%rsp 就是栈顶指针（数据结构课的栈原封不动）', []),
    ('call/ret 让函数能"记得回哪"：call 压 valP（下一条地址），ret 弹出进 PC —— 后进先出保证嵌套调用逐层返回', []),
], t=5.1, h=2.25, size=15, gap=8)
add_notes(s, '强调隐式 %rsp：这四条指令的源操作数不来自指令字节，而是写死 %rsp。call=push 返回地址+跳转，ret=弹出地址进 PC。呼应数据结构课的栈：push 先挪指针再放元素，pop 先取元素再挪指针。')

# ============================================================
# 7. 印象深刻：弹栈
# ============================================================
s = new_slide()
add_title(s, '印象深刻：popq %rsp 的写回顺序', '7')
bullets(s, [
    ('场景（官方测试 poptest.yo）', ['%rsp = 0x100；先 pushq %rax（%rax=0xABCD）→ 内存[0xf8] = 0xABCD，%rsp = 0xf8', '再执行 popq %rsp：一条指令要向 %rsp 写两次 —— 新栈顶 valE=0x100，弹出的值 valM=0xABCD']),
    ('write_back 里的两行，顺序就是语义', ['正确顺序：先写 valE（%rsp=0x100），再写 valM（%rsp=0xABCD）→ 最终 %rsp=0xABCD=43981 ✓', '把两行调换：先写 valM 再写 valE → %rsp=0x100 ✗ 弹出的值被新栈顶覆盖', '规范依据：popq %rsp 时，内存读出的值必须覆盖递增后的栈指针']),
    ('体会：两个值都算对了，赋值先后不同，结果就错 —— 六阶段的先后顺序承载着架构语义', []),
], size=16, gap=11)
add_notes(s, '讲法（设坑引导）：先讲场景和两个值，然后停一下问"这两行能换顺序吗？"——助教会感兴趣，追问就顺水推舟讲反例。没人问就自己说："我一开始就写反了，跑 poptest 才发现。" 备好 pushq %rsp 的姊妹问题：压入的是旧值（decode 先读旧 rsp 进 valA，memory 写 valA，write_back 才更新），顺序同样保证。')

# ============================================================
# 8. demo：asum.yo 功能与结构
# ============================================================
s = new_slide()
add_title(s, '演示：asum.yo —— 四个 64 位整数求和', '8')
bullets(s, [
    ('程序功能：sum(array, 4)，把数组四个元素加起来存入 %rax', []),
    ('四个元素（地址 0x018 起）', ['0x000d000d000d + 0x00c000c000c0 + 0x0b000b000b00 + 0xa000a000a000 = 0xABCDABCDABCD']),
    ('运行：35 行程序，34 个时钟周期，最终 %rax=0xABCDABCDABCD，%rsp 回到 0x200，STAT=HLT', []),
    ('结构分三段', ['段1 进入：设栈顶 0x200 → call main 传参 → call sum 初始化（第 1~11 周期）', '段2 循环×4：读元素 → 累加 → 指针+8 → 计数−1 → 判断（第 12~31 周期）', '段3 返回：两次 ret 沿调用链返回 → halt（第 32~34 周期）']),
], size=16.5, gap=11)
add_notes(s, '开场演示动作：打开 demo.html（左源码右 Python 对照），或者终端跑 python cpu.py < test/asum.yo。先一句话功能，再讲三段结构，然后下一页逐段走控制流。')

# ============================================================
# 9. demo：控制流执行记录
# ============================================================
s = new_slide()
add_title(s, '控制流：执行记录表（34 个周期）', '9')
data = [
    ('段', '地址', '指令', '动作 → 去向'),
    ('1 进入', '0x000', 'irmovq stack,%rsp', '%rsp=0x200'),
    ('', '0x00a', 'call main', '压返回地址 0x13 入栈 → 跳 0x038'),
    ('', '0x038', 'irmovq array,%rdi', '参数1：%rdi=0x018（数组首地址）'),
    ('', '0x042', 'irmovq $4,%rsi', '参数2：%rsi=4（元素个数）'),
    ('', '0x04c', 'call sum', '压返回地址 0x55 → 跳 0x056'),
    ('', '0x056-0x06c', 'sum 初始化', '%r8=8（步长）%r9=1；xorq %rax,%rax 清和；andq %rsi,%rsi 设 CC'),
    ('', '0x06e', 'jmp test', '无条件 → 跳 0x087'),
    ('', '0x087', 'jne loop', 'ZF=0（count≠0）→ 跳 0x077 进入循环'),
    ('2 循环×4', '0x077', 'mrmovq (%rdi),%r10', '读元素 → %r10'),
    ('', '0x081', 'addq %r10,%rax', '累加进 %rax'),
    ('', '0x083', 'addq %r8,%rdi', '指针 +8（下一个元素）'),
    ('', '0x085', 'subq %r9,%rsi', 'count−1，顺带更新 CC'),
    ('', '0x087', 'jne loop', '第 1~3 轮 ZF=0 → 回 0x077；第 4 轮 count=0、ZF=1 → 不跳，落 0x090'),
    ('3 返回', '0x090', 'ret', '弹返回地址 0x55，%rsp 回升 → PC=0x055'),
    ('', '0x055', 'ret', '弹返回地址 0x13 → PC=0x013'),
    ('', '0x013', 'halt', 'STAT=HLT，PC 停在 0x013，程序结束'),
]
add_table(s, data, 0.85, 1.32, 11.6, (0.10, 0.16, 0.26, 0.48), font_size=11, row_h=0.335)
add_notes(s, '照表讲控制流："代码从哪里跳到哪里"：0x00a call main（压 0x13）→ main 传参 → 0x04c call sum（压 0x55）→ 0x06e 无条件跳 test → 0x087 判断进循环 → 四轮后 ZF=1 不再回跳 → 两次 ret（0x90→0x55→0x13）→ halt。要点名：循环是靠 subq 更新 ZF、jne 读 ZF 实现的；返回是弹栈链。')

# ============================================================
# 10. demo：HTML 对照页
# ============================================================
s = new_slide()
add_title(s, '演示：demo.html —— 源码与 Python 对照', '10')
data = [
    ('左侧：asum.yo 源码', '右侧：等价 Python'),
    ('irmovq stack, %rsp', 'rsp = 0x200        # 设栈顶'),
    ('call main', 'main()              # 进入主函数'),
    ('irmovq array, %rdi', 'def main():  rdi = array; rsi = 4'),
    ('irmovq $4, %rsi', 'return sum(rdi, rsi)'),
    ('call sum', '调用 sum 函数'),
    ('xorq %rax, %rax', 'total = 0          # 清累加和'),
    ('andq %rsi, %rsi  → jne loop', 'while count != 0:   # 判断条件'),
    ('mrmovq (%rdi), %r10 → addq %r10, %rax', 'total += array[start]  # 读元素累加'),
    ('addq %r8, %rdi → subq %r9, %rsi', 'start += 1; count -= 1'),
    ('ret', 'return total'),
    ('halt', 'print(main())      # 0xABCDABCDABCD'),
]
add_table(s, data, 0.85, 1.35, 11.6, (0.48, 0.52), font_size=12, row_h=0.44)
add_text(s, 0.85, 6.68, 11.6, 0.6, [
    [('网页只有两个可滚动的代码面板，逐行对照讲：每条 Y86 指令都对应右边一句 Python', 14, False, DGRAY)],
])
add_notes(s, '如果助教问这个网页是不是 AI 做的：如实说"专门为这个 .yo 程序做的对照展示页，方便对照看语义"。演示前用浏览器打开 demo.html 备用；同时终端准备好 python cpu.py < test/asum.yo，TA 要看原始输出随时切。')

# ============================================================
# 11. 源码总览
# ============================================================
s = new_slide()
add_title(s, '源码总览：一个类 + 六阶段方法 + 辅助函数', '11')
data = [
    ('部分', '内容', '说明'),
    ('机器状态', 'CPU 结构体（cpu_common.h）：memory[8192] 字节数组 / reg[16] / pc / stat / zf sf of', '跨周期保持；reg[15]=RNONE 恒 0'),
    ('暂存器', 'icode ifun rA rB cnd / valC valP valA valB valE valM', '结构体成员，阶段间小推车，每周期重装'),
    ('六阶段函数', 'fetch / decode / execute / memory_stage / write_back / update_pc', '我实现的部分，cpu.c 全文'),
    ('模板预写函数', 'read_mem / write_mem / check_cond / load_program / dump_state / main', 'cpu_common.c；助教可能跳定义问'),
]
add_table(s, data, 0.85, 1.45, 11.6, (0.15, 0.45, 0.40), font_size=12.5, row_h=0.72)
bullets(s, [
    ('read_mem / write_mem：内存唯一入口，越界统一置 stat=ADR；非法读返回 0、非法写静默拦截', []),
    ('check_cond：把 ZF/SF/OF 组合成 6 种跳转条件（le/l/e/ne/ge/g + 无条件）', []),
    ('main：主循环，fetch 后、write_back 后各查一次 stat；异常即记快照退出（保证 ADR 后写回仍执行）', []),
], t=5.18, h=2.15, size=14, gap=7)
add_notes(s, '助教经常问"这个函数在哪定义"——read_mem/write_mem/check_cond 在 cpu_common.c 顶部（9-43 行），main/dump_state 在底部，六阶段在 cpu.c。数据结构一句话：CPU 是一个结构体，memory 是字节数组、reg 是 16 个 uint64、zf/sf/of 是三个 int。')

# ============================================================
# 12-17. 六阶段（每行代码风格）
# ============================================================
stages = [
    ('阶段 1 · Fetch 取指', '12', [
        ('输入 pc，产出 icode ifun rA rB valC valP', []),
        ('① 检查取指越界：cpu->pc >= MEM_SIZE → stat=ADR 返回', []),
        ('② read_mem 读 1 字节操作码；切两半：icode=高4位、ifun=低4位', []),
        ('③ icode==I_HALT → stat=HLT 立即返回；icode>I_POPQ → stat=INS 立即返回', []),
        ('④ 按 icode 判断 need_reg / need_valC（决定指令长度 1/2/9/10 字节）', []),
        ('⑤ 需要则读寄存器字节 → rA=高4位、rB=低4位；读 8 字节常数 → valC（小端）', []),
        ('⑥ valP = pos（读过的总字节数）—— 顺序下一条地址', []),
    ]),
    ('阶段 2 · Decode 译码', '13', [
        ('输入 icode/rA/rB，产出 valA valB', []),
        ('① srcA/srcB 先默认 RNONE（没有源操作数）', []),
        ('② 按 icode 查表：rrmovq/rmmovq/OPq/pushq 的 srcA=rA；rmmovq/mrmovq/OPq/pushq/popq 的 srcB=rB', []),
        ('③ 隐式 %rsp：pushq/popq/call/ret 的 srcB=RSP；popq/ret 的 srcA=RSP', []),
        ('④ 从寄存器文件读值：valA=reg[srcA]、valB=reg[srcB]；src=RNONE(15) 读出 0', []),
        ('⑤ 典型坑：popq 的 srcA 漏设 RSP → 访存地址变成 0', []),
    ]),
    ('阶段 3 · Execute 执行', '14', [
        ('输入 valA/valB/valC，产出 valE、cnd，更新 zf sf of', []),
        ('① valE=0、cnd=0 初始化（防上一条指令残留）', []),
        ('② 按 icode 选 ALU 操作数：OPq→(valB,valA)；访存→(valB,valC)；栈→(valB,∓8)；传送→(0,valA/valC)', []),
        ('③ 是 OPq：switch(ifun) 算 add/sub/and/xor → valE，并更新 zf/sf/of（of 用补码判定）', []),
        ('④ 非 OPq：valE = aluB + aluA —— uint64 加法自动按 2^64 回绕', []),
        ('⑤ jXX/cmovXX：cnd = check_cond(cpu, ifun) —— 此处只"算"不"跳"', []),
    ]),
    ('阶段 4 · Memory 访存', '15', [
        ('输入 valE/valA/valP，产出 valM', []),
        ('① valM=0 初始化', []),
        ('② 写内存三支（地址都是 valE）：rmmovq 写 valA；pushq 写 valA（旧值）；call 写 valP（返回地址）', []),
        ('③ 读内存三支：mrmovq 读[valE]→valM；popq/ret 读[valA]（旧 %rsp 指向处）→valM', []),
        ('④ 越界 → read_mem/write_mem 统一置 stat=ADR；非法读返回 0、非法写静默拦截', []),
        ('⑤ 本阶段异常不阻止 write_back 执行（%rsp 递减照常写回）', []),
    ]),
    ('阶段 5 · Write Back 写回', '16', [
        ('输入 valE/valM/cnd，写寄存器文件', []),
        ('① dstE/dstM 先默认 RNONE（不写）', []),
        ('② 定 dstE：rrmovq/irmovq/OPq → rB；pushq/popq/call/ret → RSP', []),
        ('③ cmovXX 且 cnd 为假 → dstE 改 RNONE（数据被挡住）', []),
        ('④ 定 dstM：mrmovq/popq → rA；注意 ret 没有 dstM —— 返回地址只进 PC', []),
        ('⑤ 写入顺序：reg[dstE]=valE 先写，reg[dstM]=valM 后写 —— popq %rsp 时内存值覆盖新栈顶，顺序即语义', []),
    ]),
    ('阶段 6 · Update PC 更新PC', '17', [
        ('输入 valP/valC/valM/cnd，改 pc', []),
        ('① I_CALL → pc = valC（调用目标）', []),
        ('② I_JMP → pc = cnd ? valC : valP（execute 算好的 cnd 在这里兑现）', []),
        ('③ I_RET → pc = valM（弹栈得到的返回地址）', []),
        ('④ 其余 → pc = valP（顺序执行）', []),
        ('⑤ 只改 pc，不碰寄存器与内存 —— 周期结束，下一周期从新 pc 重新 fetch', []),
    ]),
]
for title, num, items in stages:
    s = new_slide()
    add_title(s, title, num)
    bullets(s, items, size=16.5, gap=11)
    add_notes(s, 'TA 若点此阶段：先一句话职责（输入什么产出什么），再按编号逐行讲"这行在干什么、为什么"。每行都要能展开：被追问就落到具体指令例子（如 fetch 的 need_reg：irmovq 要寄存器字节和常数共 10 字节，nop 只要 1 字节）。详细逐行稿见 Obsidian《汇报准备·四部分通关》。')

# ============================================================
# 18. 结束
# ============================================================
s = new_slide()
add_text(s, 0.85, 2.6, 11.6, 1.2, [('谢谢，请老师和同学们指正', 38, True, BLACK)], align=PP_ALIGN.CENTER)
add_text(s, 0.85, 4.0, 11.6, 0.7, [('代码仓库：FDU-ICS26-Y86-Simulator（GitHub）', 15, False, DGRAY)], align=PP_ALIGN.CENTER)
add_notes(s, '结束。等待 TA 提问。')

prs.save('assets/Y86-64模拟器汇报.pptx')
print('ppt done, slides:', len(prs.slides._sldIdLst))
