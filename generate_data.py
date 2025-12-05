import pandas as pd
import os

# 1. 确保 mock_server 文件夹存在
target_dir = "mock_server"
if not os.path.exists(target_dir):
    os.makedirs(target_dir)

print(f"📂 正在目标目录生成测试文件: {target_dir} ...")

# 2. 生成【线上基准文件】 (test_prod.xlsx)
# 包含 Alice, Bob, Charlie
df_prod = pd.DataFrame({
    'ID': [1, 2, 3],
    'Name': ['Alice', 'Bob', 'Charlie'], 
    'Score': [85, 90, 95]
})
prod_path = os.path.join(target_dir, "test_prod.xlsx")
df_prod.to_excel(prod_path, index=False)
print(f"✅ 已生成: {prod_path}")

# 3. 生成【测试对比文件】 (test_dev.xlsx)
# 包含 Alice, Bob, David (用于场景1对比测试)
df_dev = pd.DataFrame({
    'ID': [1, 2, 3],
    'Name': ['Alice', 'Bob', 'David'], # 差异点：名字变了
    'Score': [85, 88, 95]              # 差异点：分数变了
})
dev_path = os.path.join(target_dir, "test_dev.xlsx")
df_dev.to_excel(dev_path, index=False)
print(f"✅ 已生成: {dev_path}")

print("\n🎉 文件准备就绪！请去启动文件服务器吧。")