import json
from app.core.adapter import DataAdapter

def test_adapter_logic():
    print(">>> 开始测试 Adapter 适配器...")

    # 1. 模拟 UI 接口返回的复杂 JSON
    mock_api_response = [
        {"id": 1, "user": {"full_name": "Alice", "age": 18}, "exam_score": 85},
        {"id": 2, "user": {"full_name": "Bob", "age": 19}, "exam_score": 90}
    ]

    # 2. 模拟数据库里的映射规则
    # 意思：把 JSON 里的 user.full_name 拿出来，放到叫 "Name" 的列里
    mapping_rule = {
        "ID": "id",
        "Name": "user.full_name",  
        "Score": "exam_score"
    }

    print(f"📄 原始 JSON: {json.dumps(mock_api_response)}")
    print(f"🔗 映射规则: {json.dumps(mapping_rule)}")

    # 3. 调用适配器
    df = DataAdapter.json_to_dataframe(mock_api_response, mapping_rule)

    # 4. 打印结果
    print("\n✅ 转换后的 DataFrame (长得应该和 Excel 一样):")
    print("-" * 30)
    print(df)
    print("-" * 30)

    # 5. 验证是否成功
    if "Name" in df.columns and df.iloc[0]["Name"] == "Alice":
        print("\n🎉 测试通过！JSON 成功拍平为表格。")
    else:
        print("\n❌ 测试失败！数据转换有误。")

if __name__ == "__main__":
    test_adapter_logic()