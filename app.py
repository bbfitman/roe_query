import os
import pandas as pd
from datetime import datetime
from flask import Flask, render_template, request
import akshare as ak
import sqlite3
import time

app = Flask(__name__)

# 设置模板路径
app.template_folder = 'templates'
print(f"模板路径设置为: {app.template_folder}")
print(f"当前工作目录: {os.getcwd()}")
print(f"模板目录绝对路径: {os.path.abspath(app.template_folder)}")
print(f"模板目录是否存在: {os.path.exists(app.template_folder)}")

# 数据库初始化函数
def init_db():
    conn = sqlite3.connect('stock_data.db')
    cursor = conn.cursor()
    
    # 创建股票基本信息表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS stock_info (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 创建财务数据表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS financial_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        stock_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        roe REAL NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (stock_id) REFERENCES stock_info (id),
        UNIQUE(stock_id, date)
    )
    ''')
    
    # 创建查询历史表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS query_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        stock_id INTEGER NOT NULL,
        query_time DATETIME NOT NULL,
        roe_ttm REAL NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (stock_id) REFERENCES stock_info (id)
    )
    ''')
    
    conn.commit()
    conn.close()

# 初始化数据库
print("正在初始化数据库...")
init_db()
print("数据库初始化完成")

# 定义一个简单的命令行接口来手动更新所有股票数据
def update_all_stocks_data():
    """手动更新所有股票数据的命令行接口"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 获取所有股票代码
    cursor.execute('SELECT id, code, name FROM stock_info')
    stocks = cursor.fetchall()
    
    if not stocks:
        print("没有股票数据需要更新")
        conn.close()
        return
    
    print(f"开始更新{len(stocks)}只股票的数据...")
    
    success_count = 0
    fail_count = 0
    
    for stock in stocks:
        stock_id = stock['id']
        stock_code = stock['code']
        stock_name = stock['name']
        
        print(f"\n正在更新{stock_name}({stock_code})...")
        
        try:
            # 从网络获取最新数据
            financial_data = ak.stock_financial_analysis_indicator(symbol=stock_code, start_year="2020")
            
            if not financial_data.empty:
                # 清空旧数据
                cursor.execute('DELETE FROM financial_data WHERE stock_id = ?', (stock_id,))
                conn.commit()
                
                # 保存新数据
                save_financial_data_to_db(conn, stock_id, financial_data)
                
                # 更新数据更新时间
                update_stock_info_updated_at(conn, stock_id)
                update_financial_data_updated_at(conn, stock_id)
                
                print(f"{stock_name}({stock_code})更新成功")
                success_count += 1
            else:
                print(f"{stock_name}({stock_code})没有获取到数据")
                fail_count += 1
                
        except Exception as e:
            print(f"{stock_name}({stock_code})更新失败: {str(e)}")
            fail_count += 1
    
    conn.close()
    print(f"\n更新完成！成功: {success_count}, 失败: {fail_count}")

# 如果直接运行这个文件，可以作为命令行工具使用
if __name__ == '__main__':
    import sys
    
    print(f"命令行参数: {sys.argv}")
    
# 获取数据库连接
def get_db_connection():
    conn = sqlite3.connect('stock_data.db')
    conn.row_factory = sqlite3.Row
    return conn

# 从数据库获取股票ID，如果不存在则插入
def get_stock_id(conn, code, name):
    cursor = conn.cursor()
    cursor.execute('SELECT id FROM stock_info WHERE code = ?', (code,))
    result = cursor.fetchone()
    
    if result:
        return result['id']
    else:
        cursor.execute('INSERT INTO stock_info (code, name) VALUES (?, ?)', (code, name))
        conn.commit()
        return cursor.lastrowid

# 获取股票数据的最后更新时间
def get_last_update_time(conn, stock_id):
    cursor = conn.cursor()
    cursor.execute('''
    SELECT MAX(f.updated_at) as last_update_time 
    FROM financial_data f 
    WHERE f.stock_id = ?
    ''', (stock_id,))
    result = cursor.fetchone()
    
    if result['last_update_time']:
        return datetime.strptime(result['last_update_time'], '%Y-%m-%d %H:%M:%S')
    return None

# 更新股票信息表的updated_at时间
def update_stock_info_updated_at(conn, stock_id):
    cursor = conn.cursor()
    cursor.execute('''
    UPDATE stock_info 
    SET updated_at = ? 
    WHERE id = ?
    ''', (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), stock_id))
    conn.commit()

# 更新财务数据的updated_at时间
def update_financial_data_updated_at(conn, stock_id):
    cursor = conn.cursor()
    cursor.execute('''
    UPDATE financial_data 
    SET updated_at = ? 
    WHERE stock_id = ?
    ''', (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), stock_id))
    conn.commit()

# 从数据库获取财务数据
def get_financial_data_from_db(conn, stock_id):
    cursor = conn.cursor()
    cursor.execute('''
    SELECT date, roe FROM financial_data 
    WHERE stock_id = ? 
    ORDER BY date DESC
    ''', (stock_id,))
    result = cursor.fetchall()
    
    if result:
        # 转换为DataFrame
        df = pd.DataFrame(result, columns=['日期', '净资产收益率(%)'])
        # 将日期列转换为datetime类型
        df['日期'] = pd.to_datetime(df['日期'])
        return df
    return pd.DataFrame()

# 将财务数据存入数据库
def save_financial_data_to_db(conn, stock_id, financial_data):
    cursor = conn.cursor()
    
    for _, row in financial_data.iterrows():
        date_str = row['日期'].strftime('%Y-%m-%d')
        roe = row['净资产收益率(%)']
        
        # 使用INSERT OR IGNORE避免重复数据
        cursor.execute('''
        INSERT OR IGNORE INTO financial_data (stock_id, date, roe)
        VALUES (?, ?, ?)
        ''', (stock_id, date_str, roe))
    
    conn.commit()

# 保存查询历史到数据库
def save_query_history_to_db(conn, stock_id, roe_ttm):
    cursor = conn.cursor()
    cursor.execute('''
    INSERT INTO query_history (stock_id, query_time, roe_ttm) 
    VALUES (?, ?, ?)
    ''', (stock_id, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), roe_ttm))
    conn.commit()

# 获取最近10个查询记录
def get_recent_queries(limit=10):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
    SELECT s.code, s.name, q.query_time, q.roe_ttm 
    FROM query_history q 
    JOIN stock_info s ON q.stock_id = s.id 
    ORDER BY q.query_time DESC 
    LIMIT ?
    ''', (limit,))
    result = cursor.fetchall()
    conn.close()
    return result

@app.route('/', methods=['GET', 'POST'])
def index():
    # 获取最近10个查询记录
    recent_queries = get_recent_queries(10)
    
    if request.method == 'POST':
        query = request.form['query']
        # 检查是否有强制更新请求
        force_update = 'force_update' in request.form
        conn = get_db_connection()
        try:
            # 获取股票列表
            stock_list = ak.stock_info_a_code_name()
            
            # 确定股票代码和名称
            if query.isdigit():
                stock_code = str(query)
                stock_name = stock_list[stock_list['code'] == stock_code]['name'].values[0]
            else:
                stock_code = stock_list[stock_list['name'] == query]['code'].values[0]
                stock_name = query
            
            # 获取股票ID
            stock_id = get_stock_id(conn, stock_code, stock_name)
            
            # 先从数据库获取财务数据
            financial_data = get_financial_data_from_db(conn, stock_id)
            
            # 检查数据是否需要更新
            need_update = False
            
            # 情况1：数据库中没有数据或数据不足
            if financial_data.empty or len(financial_data) < 16:
                need_update = True
            # 情况2：数据超过7天未更新
            else:
                last_update_time = get_last_update_time(conn, stock_id)
                if last_update_time:
                    days_since_update = (datetime.now() - last_update_time).days
                    if days_since_update >= 7:
                        need_update = True
                        print(f"{stock_name}({stock_code})数据已超过7天未更新，需要更新")
                else:
                    need_update = True
            # 情况3：用户强制更新
            if force_update:
                need_update = True
                print(f"用户要求强制更新{stock_name}({stock_code})数据")
            
            # 如果需要更新，从网络获取最新数据
            if need_update:
                print(f"从网络获取{stock_name}({stock_code})最新数据...")
                financial_data = ak.stock_financial_analysis_indicator(symbol=stock_code, start_year="2020")
                
                if not financial_data.empty:
                    # 清空旧数据并保存新数据
                    cursor = conn.cursor()
                    cursor.execute('DELETE FROM financial_data WHERE stock_id = ?', (stock_id,))
                    conn.commit()
                    
                    # 将数据存入数据库
                    save_financial_data_to_db(conn, stock_id, financial_data)
                    
                    # 更新数据更新时间
                    update_stock_info_updated_at(conn, stock_id)
                    update_financial_data_updated_at(conn, stock_id)
                    
                    print(f"{stock_name}({stock_code})数据更新成功")
            else:
                print(f"从数据库获取{stock_name}({stock_code})数据成功")
            
            if not financial_data.empty:
                # 按日期降序排序并取前16个季度
                financial_data = financial_data.sort_values('日期', ascending=False).head(16)
                latest_12 = financial_data[['日期', '净资产收益率(%)']].head(12).copy()
                
                # 计算同比变化
                for i in range(len(latest_12)):
                    if i + 4 < len(financial_data):
                        current_roe = latest_12.iloc[i]['净资产收益率(%)']
                        last_year_roe = financial_data.iloc[i+4]['净资产收益率(%)']
                        yoy_change = ((current_roe - last_year_roe) / last_year_roe) * 100
                        latest_12.at[latest_12.index[i], '同比变化(%)'] = f"{yoy_change:.2f}%"
                    else:
                        latest_12.at[latest_12.index[i], '同比变化(%)'] = "N/A"
                
                # 计算12个ROE TTM值
                roe_ttm_values = []
                ttm_dates = []
                for i in range(12):
                    if i + 4 <= len(financial_data):
                        ttm = financial_data.iloc[i:i+4]['净资产收益率(%)'].mean()
                        roe_ttm_values.append(round(ttm, 2))
                        ttm_dates.append(financial_data.iloc[i]['日期'].strftime('%Y-%m'))
                
                # 反转数据顺序，让最新数据在右侧
                roe_ttm_values = roe_ttm_values[::-1]
                ttm_dates = ttm_dates[::-1]
                
                current_roe_ttm = roe_ttm_values[-1] if roe_ttm_values else 0  # 修改为取最后一个元素
                
                # 保存查询历史到数据库
                save_query_history_to_db(conn, stock_id, current_roe_ttm)
                
                # 将查询结果写入CSV文件（保留原有功能）
                csv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'query_history.csv')
                query_history = pd.DataFrame({
                    '查询时间': [pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')],
                    '股票代码': [stock_code],
                    '股票名称': [stock_name],
                    'ROE_TTM': [current_roe_ttm]
                })
                if not os.path.exists(csv_path):
                    query_history.to_csv(csv_path, index=False)
                else:
                    query_history.to_csv(csv_path, mode='a', header=False, index=False)
                
                # 将完整ROE数据写入CSV文件（保留原有功能）
                roe_data_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'roe_history.csv')
                save_data = latest_12.copy()
                save_data['股票代码'] = stock_code
                save_data['股票名称'] = stock_name
                save_data['查询时间'] = pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
                
                if not os.path.exists(roe_data_path):
                    save_data.to_csv(roe_data_path, index=False, encoding='utf_8_sig')
                else:
                    save_data.to_csv(roe_data_path, mode='a', header=False, index=False, encoding='utf_8_sig')
                
                conn.close()
                return render_template('result.html', 
                                    stock_name=stock_name,
                                    stock_code=stock_code,
                                    roe_data=latest_12.to_dict('records'),
                                    roe_ttm=current_roe_ttm,
                                    roe_ttm_values=roe_ttm_values,  # 已反转顺序
                                    ttm_dates=ttm_dates,           # 已反转顺序
                                    chart_data={
                                        'labels': ttm_dates,       # 已反转顺序
                                        'values': roe_ttm_values   # 已反转顺序
                                    })
            
            conn.close()
            return render_template('index.html', error="未找到该股票数据", recent_queries=recent_queries)
        except Exception as e:
            conn.close()
            return render_template('index.html', error=f"查询失败: {str(e)}", recent_queries=recent_queries)
    else:
        # 处理GET请求
        return render_template('index.html', recent_queries=recent_queries)


# 应用启动代码
if __name__ == '__main__':
    # 检查是否有命令行参数
    if len(sys.argv) > 1:
        if sys.argv[1] == '--update-all':
            update_all_stocks_data()
        else:
            print(f"未知命令: {sys.argv[1]}")
            print("可用命令:")
            print("  --update-all: 更新所有股票数据")
    else:
        # 正常启动Flask应用
        print("准备启动Flask应用...")
        print(f"Flask应用配置: {app.config}")
        # 打印所有已注册的路由
        print("已注册的路由:")
        for rule in app.url_map.iter_rules():
            print(f"\t{rule}")
        app.run(host='0.0.0.0', debug=True, port=5000)
        print("Flask应用已启动")

