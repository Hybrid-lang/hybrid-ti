# -*- coding=utf-8 -*-
import io

# 清理空行
def clean_spaceline(code):
    result = ""
    for line in io.StringIO(code):
        if line.strip():
            result += line
    return result

# 清理注释
def clean_notation(code):
    """
    清理代码中的注释
    - 单个 '#' 视为单行注释起始，该行剩余部分被忽略
    - '##' 视为多行注释块的开关（进入或退出注释块状态）
    - 在注释块内，除换行符外的内容被忽略（为了维持行号的准确）
    """
    result = ""
    # 初始化标志位，False 表示当前不在多行注释块中，True 表示在多行注释块中
    flag = False
    # code = clean_spaceline(code)
    # 逐行遍历
    for line in io.StringIO(code):
        # 初始化当前行的字符索引
        i = 0
        #for i in range(len(line)):
        # 当索引 i 小于当前行长度时，继续处理当前行的字符
        while i < len(line):
            #print(i)
            #if flag:
                #if i+1 < len(line) and line[i] == "#" and
            #else:
            #if flag:
            #    pass
            #else:
            #    if line[i] == "#":
            #        result += "\n"
            #        break
            #    else:
            #        result += line[i]
            # 检查当前字符和下一个字符是否均为 '#'，即检测 '##' 序列
            if i+1 < len(line) and line[i] == "#" and line[i+1] == "#":
                # 切换多行注释状态
                flag = not flag
                #print("+2")
                # 跳过 ##
                i += 2
            # 如果当前处于多行注释块状态 (flag 为 True)
            if flag:
                # 保留换行 用来维持准确的行号
                if line[i] == "\n":
                    result += "\n"
                else:
                    pass
            # 如果当前不处于多行注释块状态 (flag 为 False)
            else:
                # 如果遇到单个 # 直接舍弃后面所有内容
                if line[i] == "#":
                    result += "\n"
                    break
                # 否则正常
                else:
                    result += line[i]
            i += 1
    # result = clean_spaceline(result)
    return result

if __name__ == "__main__":
    code = """# 1
1/0
"""

    print(repr(clean_notation(code)))
