import pandas as pd
import os
from app.core.comparator import ExcelComparator

# 1. 造数据：生成两个稍微不一样的 Excel 文件
print(">>> 正在生成测试文件...")
df1 = pd.DataFrame({
    'ID': [1, 2, 3],
    'Name': ['Alice', 'Bob', 'Charlie'],
    'Score': [85, 90, 95]
})
df2 = pd.DataFrame({
    'ID': [1, 2, 3],
    'Name': ['Alice', 'Bob', 'David'], # 差异点：Charlie -> David
    'Score': [85, 88, 95]              # 差异点：90 -> 88
})

os.makedirs("data", exist_ok=True)
df1.to_excel("data/test_prod.xlsx", index=False)
df2.to_excel("data/test_dev.xlsx", index=False)

# 2. 调用核心模块进行比对
print(">>> 开始比对...")
comparator = ExcelComparator()
result = comparator.compare_files("data/test_prod.xlsx", "data/test_dev.xlsx")

# 3. 输出结果
import json
print("\n=== 比对结果报告 ===")
print(json.dumps(result, indent=4, ensure_ascii=False))

# 4. 简单的断言
if result["is_match"] is False and len(result["details"]) > 0:
    print("\n✅ 测试成功！成功检测到了差异。")
else:
    print("\n❌ 测试失败！没有检测到差异。")