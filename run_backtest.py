#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
套利策略回测程序
"""

import os
import sys
import json
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any

from arbitrage.backtest import Backtester
from arbitrage.data_fetch import fetch_bybit_linear_closes, fetch_mt5_closes


def load_config(config_path: str = "backtest_config.json") -> Dict[str, Any]:
    """加载回测配置"""
    default_config = {
        "strategy": {
            "window": 20,
            "num_std": 2.0
        },
        "trading": {
            "size_usd": 1000.0,
            "fee_rate": 0.0006,
            "slippage_bp": 1.0
        },
        "data": {
            "days": 30,
            "interval_min": 5,
            "use_mt5": False,
            "use_bybit": True
        },
        "output": {
            "save_results": True,
            "plot_results": True,
            "results_file": "backtest_results.json"
        }
    }
    
    if os.path.exists(config_path):
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        print(f"✅ 已加载配置文件: {config_path}")
    else:
        config = default_config
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        print(f"📝 已创建默认配置文件: {config_path}")
    
    return config


def fetch_data(config: Dict[str, Any]) -> tuple[List[float], List[float]]:
    """获取价格数据"""
    data_config = config["data"]
    days = data_config["days"]
    interval_min = data_config["interval_min"]
    
    print(f"📊 开始获取 {days} 天的数据，时间间隔: {interval_min} 分钟")
    
    paxg_data = []
    xau_data = []
    
    # 获取PAXG数据
    if data_config.get("use_bybit", True):
        try:
            paxg_data = fetch_bybit_linear_closes("PAXGUSDT", interval_min, days)
            print(f"✅ 成功获取 Bybit PAXG 数据: {len(paxg_data)} 个数据点")
        except Exception as e:
            print(f"❌ 获取 Bybit PAXG 数据失败: {e}")
            if not data_config.get("use_mt5", False):
                raise
    
    # 获取XAU数据
    if data_config.get("use_mt5", False):
        try:
            xau_data = fetch_mt5_closes("XAUUSD", interval_min, days)
            print(f"✅ 成功获取 MT5 XAU 数据: {len(xau_data)} 个数据点")
        except Exception as e:
            print(f"❌ 获取 MT5 XAU 数据失败: {e}")
            if not paxg_data:
                raise
    else:
        # 如果不使用MT5，使用模拟数据或从其他源获取
        print("⚠️ 未启用MT5，使用模拟XAU数据")
        if paxg_data:
            # 基于PAXG数据生成模拟的XAU数据（添加一些噪声）
            base_price = 1800  # 黄金基础价格
            xau_data = [base_price + np.random.normal(0, 5) for _ in range(len(paxg_data))]
    
    # 确保数据长度一致
    min_length = min(len(paxg_data), len(xau_data))
    paxg_data = paxg_data[:min_length]
    xau_data = xau_data[:min_length]
    
    print(f"📈 数据获取完成，有效数据点: {min_length}")
    return paxg_data, xau_data


def run_backtest(config: Dict[str, Any], paxg_data: List[float], xau_data: List[float]) -> Dict[str, Any]:
    """运行回测"""
    strategy_config = config["strategy"]
    trading_config = config["trading"]
    
    print(f"🚀 开始回测...")
    print(f"   策略参数: 窗口={strategy_config['window']}, 标准差={strategy_config['num_std']}")
    print(f"   交易参数: 规模=${trading_config['size_usd']}, 手续费={trading_config['fee_rate']*100:.3f}%")
    
    # 创建回测器
    backtester = Backtester(
        window=strategy_config["window"],
        num_std=strategy_config["num_std"],
        size_usd=trading_config["size_usd"],
        fee_rate=trading_config["fee_rate"],
        slippage_bp=trading_config["slippage_bp"]
    )
    
    # 运行回测
    results = backtester.run(paxg_data, xau_data)
    
    # 计算绩效指标
    metrics = backtester.metrics()
    
    print(f"✅ 回测完成!")
    print(f"   最终权益: ${metrics['final_equity']:.2f}")
    print(f"   夏普比率: {metrics['sharpe']:.3f}")
    print(f"   最大回撤: ${metrics['max_dd']:.2f}")
    
    return {
        "results": results,
        "metrics": metrics,
        "equity_series": backtester.equity_series
    }


def plot_results(results: Dict[str, Any], paxg_data: List[float], xau_data: List[float]):
    """绘制回测结果"""
    equity_series = results["equity_series"]
    backtest_results = results["results"]
    
    # 创建图表
    fig, axes = plt.subplots(3, 1, figsize=(12, 10))
    
    # 1. 价格和价差图
    ax1 = axes[0]
    ax1_twin = ax1.twinx()
    
    # 绘制价格（标准化）
    paxg_norm = np.array(paxg_data) / paxg_data[0] * 100
    xau_norm = np.array(xau_data) / xau_data[0] * 100
    
    ax1.plot(paxg_norm, label='PAXG (标准化)', color='blue', alpha=0.7)
    ax1.plot(xau_norm, label='XAU (标准化)', color='orange', alpha=0.7)
    ax1.set_ylabel('标准化价格')
    ax1.legend(loc='upper left')
    
    # 绘制价差
    spreads = [r["spread"] for r in backtest_results]
    ax1_twin.plot(spreads, label='价差', color='red', alpha=0.7)
    ax1_twin.set_ylabel('价差')
    ax1_twin.legend(loc='upper right')
    ax1.set_title('价格走势和价差')
    
    # 2. 权益曲线图
    ax2 = axes[1]
    ax2.plot(equity_series, label='权益曲线', color='green')
    ax2.set_ylabel('权益 ($)')
    ax2.set_title('权益曲线')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # 3. 信号图
    ax3 = axes[2]
    signals = [r["signal"] for r in backtest_results]
    signal_colors = {'NONE': 'gray', 'ENTER_SHORT': 'red', 'ENTER_LONG': 'green', 'EXIT': 'blue'}
    
    for i, signal in enumerate(signals):
        if signal != 'NONE':
            ax3.scatter(i, 0, c=signal_colors.get(signal, 'black'), s=20, alpha=0.6)
    
    ax3.set_ylabel('交易信号')
    ax3.set_title('交易信号')
    ax3.set_ylim(-1, 1)
    ax3.grid(True, alpha=0.3)
    
    # 添加图例
    legend_elements = [plt.scatter([], [], c=color, label=label) 
                      for label, color in signal_colors.items() if label != 'NONE']
    ax3.legend(handles=legend_elements)
    
    plt.tight_layout()
    plt.savefig('backtest_results.png', dpi=300, bbox_inches='tight')
    print("📊 回测图表已保存为: backtest_results.png")
    plt.show()


def save_results(results: Dict[str, Any], config: Dict[str, Any]):
    """保存回测结果"""
    output_file = config["output"]["results_file"]
    
    # 准备保存的数据
    save_data = {
        "timestamp": datetime.now().isoformat(),
        "config": config,
        "metrics": results["metrics"],
        "final_equity": results["equity_series"][-1] if results["equity_series"] else 0,
        "total_trades": len([r for r in results["results"] if r["signal"] != "NONE"])
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(save_data, f, indent=2, ensure_ascii=False)
    
    print(f"💾 回测结果已保存到: {output_file}")


def main():
    """主函数"""
    print("🎯 套利策略回测程序")
    print("=" * 50)
    
    # 加载配置
    config = load_config()
    
    try:
        # 获取数据
        paxg_data, xau_data = fetch_data(config)
        
        if len(paxg_data) < 50 or len(xau_data) < 50:
            print("❌ 数据不足，至少需要50个数据点")
            return
        
        # 运行回测
        results = run_backtest(config, paxg_data, xau_data)
        
        # 保存结果
        if config["output"]["save_results"]:
            save_results(results, config)
        
        # 绘制图表
        if config["output"]["plot_results"]:
            plot_results(results, paxg_data, xau_data)
        
        print("\n🎉 回测完成!")
        
    except Exception as e:
        print(f"❌ 回测过程中发生错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()