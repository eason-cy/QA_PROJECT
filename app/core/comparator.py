import pandas as pd
from typing import Dict, Any, Union

class ExcelComparator:
    def compare_files(self, file_path_a: str, file_path_b: str) -> Dict[str, Any]:
        """场景1入口：读取文件后比对"""
        # 读取所有 Sheet
        try:
            dfs_a = pd.read_excel(file_path_a, sheet_name=None)
            dfs_b = pd.read_excel(file_path_b, sheet_name=None)
        except Exception as e:
            return {"is_match": False, "status": "failed", "error_msg": f"文件读取失败: {str(e)}"}
        
        return self.compare_dataframes(dfs_a, dfs_b)

    def compare_mixed(self, df_from_excel: pd.DataFrame, df_from_api: pd.DataFrame) -> Dict[str, Any]:
        """场景2入口：Excel DataFrame vs API DataFrame"""
        # 为了复用逻辑，我们把单个 DataFrame 包装成 {"Sheet1": df} 的字典格式
        # 默认 API 数据对应 Excel 的第一个 Sheet
        return self.compare_dataframes(
            {"API_Data": df_from_excel}, 
            {"API_Data": df_from_api}
        )

    def compare_dataframes(self, data_a: Dict[str, pd.DataFrame], data_b: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """
        通用核心：纯粹的数据比对逻辑 (不涉及文件 IO)
        data_a, data_b 都是字典: {'Sheet名': DataFrame}
        """
        report = {
            "is_match": True,
            "details": [],
            "status": "success",
            "error_msg": ""
        }

        # 1. 结构校验 (Sheet 名)
        sheets_a = set(data_a.keys())
        sheets_b = set(data_b.keys())
        common_sheets = sheets_a.intersection(sheets_b)

        if not common_sheets:
             # 如果是单表比对，可能 Sheet 名不一样，但这不重要，强行比对第一个
             if len(sheets_a) == 1 and len(sheets_b) == 1:
                 common_sheets = [list(sheets_a)[0]]
                 # 把 B 的 key 换成和 A 一样，方便后续取值
                 data_b[list(sheets_a)[0]] = data_b.pop(list(sheets_b)[0])
             else:
                report["is_match"] = False
                report["details"].append({"type": "structure_diff", "message": "Sheet 名称完全不匹配"})
                return report

        # 2. 逐个 Sheet 比对
        for sheet in common_sheets:
            df_a = data_a[sheet]
            df_b = data_b[sheet]
            
            # 对齐列名 (防止 API 转换出来的列顺序不一样)
            # 这一步很重要！取交集列进行比对
            common_cols = list(set(df_a.columns) & set(df_b.columns))
            if len(common_cols) < len(df_a.columns):
                 report["details"].append({"type": "columns_diff", "message": f"Sheet [{sheet}] 列名不完全匹配，只比对公共列"})
            
            # 只取公共列进行比对，并按相同顺序排序
            df_a = df_a[common_cols].sort_index(axis=1)
            df_b = df_b[common_cols].sort_index(axis=1)

            try:
                # 核心比对
                diff = df_a.compare(df_b, result_names=("base", "test"))
                if not diff.empty:
                    report["is_match"] = False
                    for idx, row in diff.iterrows():
                        for col in common_cols:
                            if (col, "base") in row.index and not pd.isna(row[(col, "base")]):
                                base_val = row[(col, "base")]
                                test_val = row[(col, "test")]
                                if str(base_val) != str(test_val):
                                    report["details"].append({
                                        "sheet": sheet,
                                        "row_index": idx + 2,
                                        "column": col,
                                        "base_value": str(base_val),
                                        "test_value": str(test_val),
                                        "type": "content_diff"
                                    })
            except Exception as e:
                report["is_match"] = False
                report["details"].append({"type": "error", "message": str(e)})

        return report