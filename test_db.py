import sqlite3
import pandas as pd

# 测试数据库连接
def test_db_connection():
    print("测试数据库连接...")
    try:
        conn = sqlite3.connect('stock_data.db')
        print("数据库连接成功!")
        
        # 测试表结构
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        print("数据库中的表:", [table[0] for table in tables])
        
        # 测试数据
        cursor.execute("SELECT COUNT(*) FROM stock_info")
        stock_count = cursor.fetchone()[0]
        print(f"股票信息表中的记录数: {stock_count}")
        
        cursor.execute("SELECT COUNT(*) FROM financial_data")
        financial_count = cursor.fetchone()[0]
        print(f"财务数据表中的记录数: {financial_count}")
        
        conn.close()
        return True
    except Exception as e:
        print(f"数据库连接失败: {str(e)}")
        return False

# 测试数据获取
def test_data_retrieval():
    print("\n测试数据获取...")
    try:
        conn = sqlite3.connect('stock_data.db')
        conn.row_factory = sqlite3.Row
        
        # 获取所有股票信息
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM stock_info LIMIT 5")
        stocks = cursor.fetchall()
        
        if stocks:
            print("前5条股票信息:")
            for stock in stocks:
                print(f"ID: {stock['id']}, 代码: {stock['code']}, 名称: {stock['name']}")
        else:
            print("股票信息表为空")
        
        conn.close()
        return True
    except Exception as e:
        print(f"数据获取失败: {str(e)}")
        return False

if __name__ == "__main__":
    test_db_connection()
    test_data_retrieval()
