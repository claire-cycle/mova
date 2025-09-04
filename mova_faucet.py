#!/usr/bin/env python
# -*- coding: utf-8 -*-

import requests
import json
import time
import random
import os
import logging
from datetime import datetime

# 配置日志
log_dir = "logs"
os.makedirs(log_dir, exist_ok=True)
log_file = os.path.join(log_dir, f"mova_faucet_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("mova_faucet")

# 请求URL
URL = "https://faucet.mars.movachain.com/api/faucet/v1/transfer"

# 伪装请求头
def get_headers():
    # 随机生成User-Agent
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.114 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0",
        "Mozilla/5.0 (Android 12; Mobile; rv:68.0) Gecko/68.0 Firefox/96.0",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.0 Mobile/15E148 Safari/604.1",
        "Mozilla/5.0 (Linux; Android 12; SM-G998B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/96.0.4664.45 Mobile Safari/537.36",
        "Mozilla/5.0 (Linux; Android 11; Pixel 5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.210 Mobile Safari/537.36"
    ]
    
    # 随机选择一个User-Agent
    user_agent = random.choice(user_agents)
    
    # 随机选择移动设备或桌面设备
    is_mobile = "Mobile" in user_agent or "Android" in user_agent or "iPhone" in user_agent
    mobile_value = "?1" if is_mobile else "?0"
    platform = "\"Android\"" if "Android" in user_agent else "\"iOS\"" if "iPhone" in user_agent else "\"Windows\""
    
    headers = {
        "accept": "*/*",
        "accept-language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
        "content-type": "application/json",
        "priority": "u=1, i",
        "sec-ch-ua": "\"Not;A=Brand\";v=\"99\", \"Microsoft Edge\";v=\"139\", \"Chromium\";v=\"139\"",
        "sec-ch-ua-mobile": mobile_value,
        "sec-ch-ua-platform": platform,
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": user_agent,
        "referrer": "https://faucet.mars.movachain.com/"
    }
    
    return headers

# 读取钱包地址
def read_wallets(file_path="wallet.txt"):
    try:
        with open(file_path, 'r') as f:
            wallets = [line.strip() for line in f if line.strip()]
        logger.info(f"成功读取 {len(wallets)} 个钱包地址")
        return wallets
    except Exception as e:
        logger.error(f"读取钱包地址文件失败: {e}")
        return []

# 读取代理
def read_proxies(file_path="proxy.txt"):
    try:
        if not os.path.exists(file_path):
            logger.warning(f"代理文件 {file_path} 不存在，将不使用代理")
            return []
        
        with open(file_path, 'r') as f:
            proxies = [line.strip() for line in f if line.strip()]
        
        logger.info(f"成功读取 {len(proxies)} 个代理")
        return proxies
    except Exception as e:
        logger.error(f"读取代理文件失败: {e}")
        return []

# 发送请求
def request_faucet(wallet_address, proxy=None):
    headers = get_headers()
    payload = {"to": wallet_address}
    
    # 准备代理
    proxies = None
    if proxy:
        if proxy.startswith("http"):
            proxies = {"http": proxy, "https": proxy}
        else:
            proxies = {"http": f"http://{proxy}", "https": f"http://{proxy}"}
        logger.info(f"使用代理: {proxy}")
    
    try:
        logger.info(f"正在为钱包 {wallet_address} 请求水龙头...")
        response = requests.post(
            URL, 
            headers=headers, 
            json=payload, 
            proxies=proxies, 
            timeout=30
        )
        
        # 解析响应
        try:
            result = response.json()
            if response.status_code == 200 and result.get("error") == "200":
                logger.info(f"钱包 {wallet_address} 领水成功! 交易哈希: {result.get('data')}")
                return True, result.get('data')
            else:
                error_msg = result.get('data', '未知错误')
                logger.warning(f"钱包 {wallet_address} 领水失败: {error_msg}")
                return False, error_msg
        except json.JSONDecodeError:
            logger.error(f"钱包 {wallet_address} 领水失败: 无法解析响应 - {response.text}")
            return False, "无法解析响应"
            
    except requests.exceptions.ProxyError:
        logger.error(f"钱包 {wallet_address} 领水失败: 代理连接错误")
        return False, "代理连接错误"
    except requests.exceptions.Timeout:
        logger.error(f"钱包 {wallet_address} 领水失败: 请求超时")
        return False, "请求超时"
    except requests.exceptions.ConnectionError:
        logger.error(f"钱包 {wallet_address} 领水失败: 连接错误")
        return False, "连接错误"
    except Exception as e:
        logger.error(f"钱包 {wallet_address} 领水失败: {str(e)}")
        return False, str(e)

# 主函数
def main():
    logger.info("===== MOVA 水龙头批量请求工具启动 =====")
    
    # 读取钱包地址和代理
    wallets = read_wallets()
    proxies = read_proxies()
    
    if not wallets:
        logger.error("没有找到有效的钱包地址，程序退出")
        return
    
    # 统计
    success_count = 0
    fail_count = 0
    
    # 遍历钱包地址发送请求
    for i, wallet in enumerate(wallets):
        # 选择代理（如果有）
        proxy = None
        if proxies:
            proxy = proxies[i % len(proxies)]  # 循环使用代理
        
        # 发送请求
        success, msg = request_faucet(wallet, proxy)
        
        # 更新统计
        if success:
            success_count += 1
        else:
            fail_count += 1
        
        # 随机延迟，避免请求过于频繁
        if i < len(wallets) - 1:  # 如果不是最后一个钱包
            delay = random.uniform(3, 8)  # 随机延迟3-8秒
            logger.info(f"等待 {delay:.2f} 秒后继续下一个请求...")
            time.sleep(delay)
    
    # 输出统计结果
    logger.info("===== 请求完成 =====")
    logger.info(f"总计: {len(wallets)} 个钱包")
    logger.info(f"成功: {success_count} 个")
    logger.info(f"失败: {fail_count} 个")
    logger.info(f"日志已保存至: {log_file}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("程序被用户中断")
    except Exception as e:
        logger.critical(f"程序发生未处理的异常: {e}")