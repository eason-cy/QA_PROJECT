import requests
import concurrent.futures
import time

# 配置压测参数
BASE_URL = "http://127.0.0.1:8000/api/v1"
CONCURRENT_USERS = 50  # 模拟 50 个用户同时点击
TASK_ID = "task_1001"

def simulate_user(user_id):
    """模拟单个用户的行为：点击提交 -> 记录耗时"""
    start_ts = time.time()
    try:
        # 发送请求
        resp = requests.post(f"{BASE_URL}/async/submit", json={"task_id": TASK_ID}, timeout=5)
        duration = time.time() - start_ts
        
        if resp.status_code == 200:
            return {"status": "OK", "time": duration}
        else:
            return {"status": "FAIL", "code": resp.status_code, "time": duration}
    except Exception as e:
        return {"status": "ERROR", "msg": str(e), "time": time.time() - start_ts}

def run_stress_test():
    print(f"🔥 [压力测试开始] 模拟 {CONCURRENT_USERS} 个并发用户同时提交任务...")
    print(f"🎯 目标接口: {BASE_URL}/async/submit")
    
    start_all = time.time()
    results = []

    # 使用线程池瞬间发起并发请求
    with concurrent.futures.ThreadPoolExecutor(max_workers=CONCURRENT_USERS) as executor:
        # map 会并行执行
        futures = list(executor.map(simulate_user, range(CONCURRENT_USERS)))
        results = futures

    total_time = time.time() - start_all
    
    # --- 统计结果 ---
    success_count = sum(1 for r in results if r['status'] == "OK")
    fail_count = CONCURRENT_USERS - success_count
    avg_response_time = sum(r['time'] for r in results) / CONCURRENT_USERS
    max_response_time = max(r['time'] for r in results)

    print("\n" + "="*40)
    print("📊 压测报告 (Stress Test Report)")
    print("="*40)
    print(f"并发用户数 : {CONCURRENT_USERS}")
    print(f"成功请求数 : {success_count} ✅")
    print(f"失败请求数 : {fail_count} ❌")
    print(f"总耗时     : {total_time:.4f} 秒")
    print("-" * 40)
    print(f"平均响应时间 (AVG) : {avg_response_time:.4f} 秒")
    print(f"最大响应时间 (MAX) : {max_response_time:.4f} 秒")
    print(f"系统吞吐量 (QPS)   : {success_count / total_time:.2f} req/s")
    print("="*40)

    if success_count == CONCURRENT_USERS and max_response_time < 1.0:
        print("\n🚀 结论: Day 3 的异步架构非常完美！所有请求在 1秒内 响应。")
    else:
        print("\n⚠️ 结论: 系统存在性能瓶颈，建议检查数据库锁或线程池配置。")

if __name__ == "__main__":
    run_stress_test()