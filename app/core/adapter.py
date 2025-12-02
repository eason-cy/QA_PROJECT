import pandas as pd
from typing import List, Dict, Any
import logging

# 1. 引入日志模块
logger = logging.getLogger(__name__)

class DataAdapter:
    @staticmethod
    def json_to_dataframe(json_data: List[Dict[str, Any]], mapping_rule: Dict[str, str]) -> pd.DataFrame:
        if not json_data:
            return pd.DataFrame(columns=mapping_rule.keys())

        cleaned_rows = []
        
        # 用于记录缺失的字段，避免每行都打印日志刷屏
        missing_fields = set()

        for item in json_data:
            row = {}
            for excel_col, json_path in mapping_rule.items():
                val = DataAdapter._get_value_by_path(item, json_path)
                
                # 2. 核心改进：检测映射不匹配
                if val is None:
                    missing_fields.add(f"{excel_col}->{json_path}")
                
                row[excel_col] = val
            cleaned_rows.append(row)

        # 3. 集中打印警告
        if missing_fields:
            logger.warning(f"⚠️ 字段映射警告: 以下字段在 API 响应中未找到数据: {missing_fields}")

        df = pd.DataFrame(cleaned_rows)
        return df

    @staticmethod
    def _get_value_by_path(data: Dict, path: str) -> Any:
        try:
            keys = path.split('.')
            value = data
            for k in keys:
                if isinstance(value, dict):
                    value = value.get(k)
                else:
                    return None # 结构不对，直接返回 None
                
                if value is None:
                    return None
            return value
        except Exception:
            return None