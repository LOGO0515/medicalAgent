"""
华佗数据集处理模块（已废弃）
注意：如果华佗数据集已经处理并导入到Milvus向量数据库中，则不需要使用此模块。
此模块仅用于数据预处理阶段，将原始数据集转换为向量并导入Milvus。
如果数据已经在Milvus中，请直接使用RAG服务进行检索。
"""
import pandas as pd
from pathlib import Path
from typing import Optional
from ..config.settings import settings


class HuatuoProcessor:
    """华佗数据集处理器"""
    
    def __init__(self):
        self.raw_dir = Path(settings.HUATUO_DATA_DIR)
        self.processed_dir = Path(settings.HUATUO_PROCESSED_DIR)
        self.processed_dir.mkdir(parents=True, exist_ok=True)
    
    def load_dataset(self, file_path: Optional[str] = None) -> pd.DataFrame:
        """
        加载华佗数据集
        
        Args:
            file_path: 数据集文件路径，如果为None则从默认路径加载
            
        Returns:
            数据集DataFrame
        """
        if file_path is None:
            # 尝试从多个可能的路径加载
            possible_paths = [
                self.raw_dir / "format_data.jsonl",
                self.raw_dir / "huatuo_dataset.csv",
                self.processed_dir / "format_data.jsonl",
            ]
            
            for path in possible_paths:
                if path.exists():
                    file_path = str(path)
                    break
            else:
                raise FileNotFoundError(f"未找到数据集文件，请检查以下路径: {possible_paths}")
        
        file_path = Path(file_path)
        
        if file_path.suffix == ".jsonl":
            df = pd.read_json(file_path, lines=True)
        elif file_path.suffix == ".csv":
            df = pd.read_csv(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {file_path.suffix}")
        
        return df
    
    def process_dataset(self, df: pd.DataFrame, output_dir: Optional[str] = None) -> Path:
        """
        处理数据集，提取医疗知识并保存为文本文件
        
        Args:
            df: 数据集DataFrame
            output_dir: 输出目录，如果为None则使用默认处理目录
            
        Returns:
            输出目录路径
        """
        output_dir = Path(output_dir) if output_dir else self.processed_dir
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # 创建医疗知识文档目录
        docs_dir = output_dir / "medical_docs"
        docs_dir.mkdir(parents=True, exist_ok=True)
        
        # 处理数据并保存为文本文件
        # 这里假设数据集包含question和answer字段
        # 根据实际数据集结构调整
        for idx, row in df.iterrows():
            # 提取问题和答案
            question = row.get("question", "")
            answer = row.get("answer", "")
            
            if not question or not answer:
                continue
            
            # 创建文档内容
            content = f"问题：{question}\n\n回答：{answer}\n\n"
            
            # 保存为文本文件
            doc_file = docs_dir / f"doc_{idx:06d}.txt"
            with open(doc_file, "w", encoding="utf-8") as f:
                f.write(content)
        
        print(f"处理完成，共生成 {len(list(docs_dir.glob('*.txt')))} 个文档")
        return docs_dir
    
    def get_statistics(self, df: pd.DataFrame) -> dict:
        """
        获取数据集统计信息
        
        Args:
            df: 数据集DataFrame
            
        Returns:
            统计信息字典
        """
        stats = {
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "columns": df.columns.tolist(),
            "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
            "memory_usage_mb": df.memory_usage(deep=True).sum() / 1024 / 1024
        }
        
        return stats


if __name__ == "__main__":
    processor = HuatuoProcessor()
    
    # 加载数据集
    df = processor.load_dataset()
    print(f"数据集形状: {df.shape}")
    print(f"列名: {df.columns.tolist()}")
    
    # 获取统计信息
    stats = processor.get_statistics(df)
    print(f"\n统计信息: {stats}")
    
    # 处理数据集
    docs_dir = processor.process_dataset(df)
    print(f"\n文档保存目录: {docs_dir}")
