from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# 如果以后要换 MySQL，只需要改这一行
SQLALCHEMY_DATABASE_URL = "sqlite:///./tasks.db"

# check_same_thread 是 SQLite 专用配置，MySQL 不需要
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# 依赖注入函数：用于在 API 中获取数据库会话
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()