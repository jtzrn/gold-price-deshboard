#!/usr/bin/env python3
"""
贵金属价格抓取脚本
使用 Tavily API 获取实时金价、银价
建议每 5-10 分钟运行一次
"""

import json
import subprocess
import re
from datetime import datetime
import os

TAVILY_API_KEY = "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"
DATA_FILE = "prices.json"

def run_tavily_search(query):
    """使用 Tavily API 搜索"""
    curl_cmd = [
        "curl", "-s", "-X", "POST", "https://api.tavily.com/search",
        "-H", "Content-Type: application/json",
        "-d", json.dumps({
            "api_key": TAVILY_API_KEY,
            "query": query,
            "search_depth": "basic",
            "max_results": 5
        })
    ]
    
    try:
        result = subprocess.run(curl_cmd, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            return json.loads(result.stdout)
    except Exception as e:
        print(f"搜索失败: {e}")
    return None

def extract_gold_price(data):
    """从搜索结果提取金价"""
    if not data or 'results' not in data:
        return None
    
    for result in data['results']:
        content = result.get('content', '')
        # 匹配水贝金价 如 "1263元/克" "1289 元/克"
        match = re.search(r'(\d{3,4})\s*元/克', content)
        if match:
            price = int(match.group(1))
            if 1000 < price < 2000:  # 合理价格范围
                return price
    return None

def extract_silver_price(data):
    """从搜索结果提取银价"""
    if not data or 'results' not in data:
        return None
    
    for result in data['results']:
        content = result.get('content', '')
        # 匹配国际银价 如 "76.73 美元/盎司"
        match = re.search(r'(\d+\.?\d*)\s*美元/盎司', content)
        if match:
            price = float(match.group(1))
            if 50 < price < 150:  # 合理价格范围
                return price
    return None

def update_prices():
    """更新价格数据"""
    print(f"[{datetime.now()}] 开始抓取数据...")
    
    # 抓取金价
    print("  抓取水贝金价...")
    gold_data = run_tavily_search("水贝黄金价格 今天 足金999 元/克")
    gold_price = extract_gold_price(gold_data)
    
    # 抓取银价
    print("  抓取国际银价...")
    silver_data = run_tavily_search("国际白银价格 今天 美元/盎司 现货黄金")
    silver_price = extract_silver_price(silver_data)
    
    # 读取现有数据（用于计算涨跌）
    old_data = {}
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                old_data = json.load(f)
        except:
            pass
    
    # 构建新数据
    new_data = {
        "timestamp": datetime.now().isoformat(),
    }
    
    if gold_price:
        old_gold = old_data.get('gold', gold_price)
        change = gold_price - old_gold
        change_pct = (change / old_gold * 100) if old_gold else 0
        
        new_data.update({
            "gold": gold_price,
            "goldChange": f"{'↑' if change >= 0 else '↓'} {abs(change)} ({abs(change_pct):.2f}%)",
            "goldUp": change >= 0,
            "intlGold": f"${int(gold_price * 2.1)}",  # 估算国际金价
            "brandGold": f"~{gold_price + 280}-{gold_price + 350}"
        })
    else:
        # 使用旧数据
        new_data.update({k: old_data.get(k, '--') for k in ['gold', 'goldChange', 'goldUp', 'intlGold', 'brandGold']})
    
    if silver_price:
        old_silver = old_data.get('silver', silver_price)
        change = silver_price - old_silver
        change_pct = (change / old_silver * 100) if old_silver else 0
        
        new_data.update({
            "silver": silver_price,
            "silverChange": f"{'↑' if change >= 0 else '↓'} {abs(change_pct):.1f}%",
            "silverUp": change >= 0,
            "silverTD": f"¥{int(silver_price * 244)}/千克",  # 估算
            "shubeiSilver": f"¥{int(silver_price * 0.26)}-{int(silver_price * 0.33)}/克"
        })
    else:
        # 使用旧数据
        new_data.update({k: old_data.get(k, '--') for k in ['silver', 'silverChange', 'silverUp', 'silverTD', 'shubeiSilver']})
    
    # 保存数据
    with open(DATA_FILE, 'w') as f:
        json.dump(new_data, f, indent=2, ensure_ascii=False)
    
    print(f"  ✓ 金价: {new_data.get('gold', 'N/A')}")
    print(f"  ✓ 银价: {new_data.get('silver', 'N/A')}")
    print(f"[{datetime.now()}] 数据更新完成!")
    
    return new_data

if __name__ == "__main__":
    update_prices()
