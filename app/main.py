from fastapi import FastAPI
from app.api import endpoints
from fastapi.responses import JSONResponse
app = FastAPI(
    title="Data Verifier Service",
    description="字节跳动训练营项目 - 数据一致性校验服务",
    version="1.0.0"
)

# 注册我们刚才写的接口路由
app.include_router(endpoints.router, prefix="/api/v1", tags=["Verification"])
@app.get("/mock/ui_data", tags=["Mock"])
def get_mock_ui_data():
    """
    模拟业务系统返回的复杂 JSON 数据
    注意：结构和 Excel 不完全一致，包含嵌套字典
    """
    data = [
        # ID=1: 对应 Excel 里的 Alice (分数不一样，模拟差异)
        {
            "id": 1,
            "user": {"full_name": "Alice", "age": 18}, 
            "exam_score": 85,  # Excel 是 85，这里也是 85 (一致)
            "ignore_me": "useless data"
        },
        # ID=2: 对应 Excel 里的 Bob
        {
            "id": 2,
            "user": {"full_name": "Bob", "age": 19},
            "exam_score": 90   # Excel 是 90 (一致)
        },
        # ID=3: 对应 Excel 里的 David (Excel原本是Charlie，模拟姓名不一致)
        {
            "id": 3,
            "user": {"full_name": "David", "age": 20}, # Excel 是 Charlie
            "exam_score": 95   # Excel 是 95 (一致)
        }
    ]
    return JSONResponse(content=data)

@app.get("/")
def read_root():
    return {"message": "Service is running. Please go to /docs to use the API."}

if __name__ == "__main__":
    import uvicorn
    # 启动服务，端口 8000
    uvicorn.run(app, host="0.0.0.0", port=8000)