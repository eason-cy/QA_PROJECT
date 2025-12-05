from app.core.comparator import ExcelComparator
from app.core.fetcher import FileFetcher
import os

def test_exceptions():
    print(">>> 开始异常处理测试...")
    
    # 1. 制造一个“假冒伪劣”的 Excel 文件 (其实是个文本文件)
    os.makedirs("data", exist_ok=True)
    with open("data/bad_file.xlsx", "w") as f:
        f.write("I am not an excel file")
    
    # 2. 制造一个正常的
    import pandas as pd
    pd.DataFrame({"A": [1]}).to_excel("data/good_file.xlsx", index=False)

    comparator = ExcelComparator()
    
    # 测试场景：文件格式异常
    print("--- 测试: 文件格式错误 ---")
    result = comparator.compare_files("data/good_file.xlsx", "data/bad_file.xlsx")
    print(f"结果: {result['status']} - {result['error_msg']}")
    
    # 验证是否捕获到了
    if "损坏" in result['error_msg'] or "解析失败" in result['error_msg']:
         print("✅ 成功捕获文件损坏异常！")
    else:
         print("❌ 异常捕获失败！")

    # 测试场景：网络下载异常 (Fetcher)
    print("\n--- 测试: 网络 404 错误 ---")
    fetcher = FileFetcher()
    try:
        # 故意给一个不存在的 URL
        fetcher.fetch_from_url("https://www.google.com/nothing_here.xlsx")
    except RuntimeError as e:
        print(f"✅ 成功捕获网络异常: {e}")
    except Exception as e:
        print(f"❌ 捕获了错误的异常类型: {type(e)}")

if __name__ == "__main__":
    test_exceptions()