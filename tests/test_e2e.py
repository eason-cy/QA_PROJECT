import pytest
import requests
import time

# 基础 URL，确保你的服务开在 8000 端口
BASE_URL = "http://127.0.0.1:8000/api/v1"

class TestDataVerifier:
    
    # 场景 1: 正常的异步任务全流程 (Happy Path)
    def test_async_task_workflow(self):
        print("\n>>> [Case 1] 测试异步任务全流程...")
        
        # 1. 提交任务
        payload = {"task_id": "task_1001"}
        resp = requests.post(f"{BASE_URL}/async/submit", json=payload)
        
        # 断言: 接口必须秒回 200
        assert resp.status_code == 200
        data = resp.json()
        assert "execution_id" in data
        exec_id = data["execution_id"]
        print(f"   Step 1: 提交成功, ID: {exec_id}")
        
        # 2. 轮询状态 (模拟客户端等待)
        max_retries = 10
        final_status = ""
        
        for i in range(max_retries):
            time.sleep(1) # 等 1 秒
            status_resp = requests.get(f"{BASE_URL}/task/{exec_id}/status")
            assert status_resp.status_code == 200
            
            status_data = status_resp.json()
            final_status = status_data["status"]
            print(f"   Step 2: 第 {i+1} 次轮询状态: {final_status}")
            
            if final_status == "COMPLETED":
                # 3. 验证比对结果
                report = status_data["report"]
                assert report["is_match"] is False  # 我们知道 task_1001 是有差异的
                # 验证是否抓到了具体的差异点 (David)
                diff_str = str(report["details"])
                assert "David" in diff_str
                print("   Step 3: 结果验证通过 (成功发现差异)")
                break
        
        assert final_status == "COMPLETED", "测试失败: 10秒内任务未完成"

    # 场景 2: 异常场景 - 任务 ID 不存在
    def test_task_not_found(self):
        print("\n>>> [Case 2] 测试不存在的任务 ID...")
        payload = {"task_id": "task_9999_ghost"}
        resp = requests.post(f"{BASE_URL}/async/submit", json=payload)
        
        # 断言: 必须返回 404
        assert resp.status_code == 404
        print("   验证通过: 正确返回 404 Error")

    # 场景 3: 验证 HTML 报告接口是否通畅
    def test_html_report_access(self):
        print("\n>>> [Case 3] 测试 HTML 报告访问...")
        # 先利用 Case 1 的逻辑快速提交一个
        resp = requests.post(f"{BASE_URL}/async/submit", json={"task_id": "task_1001"})
        exec_id = resp.json()["execution_id"]
        time.sleep(2) # 等它跑完
        
        # 请求 HTML 接口
        html_resp = requests.get(f"{BASE_URL}/task/{exec_id}/report")
        assert html_resp.status_code == 200
        assert "<html" in html_resp.text
        assert "数据一致性校验报告" in html_resp.text
        print("   验证通过: HTML 报告可以正常下载/查看")

if __name__ == "__main__":
    # 如果直接运行脚本，调用 pytest
    pytest.main(["-v", "tests/test_e2e.py"])