#!/usr/bin/env python
"""
测试铁路电子客票提取功能
"""

import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.core.invoice.railway_ticket_extractor import RailwayTicketExtractor

def test_railway_ticket():
    """测试铁路客票提取功能"""
    
    # 测试文本（模拟从 PDF 提取的单个大文本块）
    test_text = """|电子发票 (铁路电子客票) 统 一 发 票 监 国 制 全 章 国家税务总局 发票号码:26319166100005051812 开票日期:2026 年 04 月 24 日 上 局 海 市 税 务 上海虹桥 镇江南 G1204 站 站 Shanghaihongqiao Zhenjiangnan 2026 年 04 月 09 日 09:33 开 03 车 15B 号 二等座 ￥ 110.00 票价：3426261971****223X 孙智明 电子客票号:6610063086040995849882026 购买方名称：宝利苏迪焊接技术 (上海) 有限公司 统一社会信用代码:91310000767947531E 买票请到 12306 发货请到 95306 中国铁路祝您旅途愉快|"""
    
    print("=" * 100)
    print("铁路电子客票提取测试")
    print("=" * 100)
    
    # 创建提取器
    extractor = RailwayTicketExtractor()
    
    # 模拟单个文本块
    text_blocks = [{"type": "text_combine", "text": test_text}]
    
    # 检测是否为铁路客票
    is_railway = extractor.is_railway_ticket(text_blocks)
    print(f"\n检测结果：{'是铁路电子客票' if is_railway else '不是铁路电子客票'}")
    
    if is_railway:
        # 提取字段
        print("\n正在提取字段...")
        result = extractor.extract_from_blocks(text_blocks)
        
        # 显示结果
        print("\n提取结果:")
        print("-" * 100)
        for key, value in result.items():
            if value:
                print(f"  {key}: {value}")
        print("-" * 100)
        
        # 验证关键字段
        print("\n关键字段验证:")
        expected_fields = {
            "发票号码": "26319166100005051812",
            "开票日期": "2026-04-24",
            "购买方名称": "宝利苏迪焊接技术 (上海) 有限公司",
            "购买方税号": "91310000767947531E",
            "价税合计": "110.00",
            "销售方名称": "中国铁路",
            "税率": "9%",
        }
        
        all_correct = True
        for field, expected_value in expected_fields.items():
            actual_value = result.get(field)
            if actual_value == expected_value:
                print(f"  ✅ {field}: {actual_value}")
            else:
                print(f"  ❌ {field}: 期望={expected_value}, 实际={actual_value}")
                all_correct = False
        
        # 验证金额和税额计算
        print("\n金额和税额计算验证:")
        if result.get("金额") and result.get("税额"):
            amount = float(result["金额"])
            tax = float(result["税额"])
            total = float(result["价税合计"])
            
            # 验证计算是否正确
            expected_amount = round(total / 1.09, 2)
            expected_tax = round(total / 1.09 * 0.09, 2)
            
            if abs(amount - expected_amount) < 0.01:
                print(f"  ✅ 金额计算正确：{amount} (价税合计/{1.09})")
            else:
                print(f"  ❌ 金额计算错误：期望={expected_amount}, 实际={amount}")
                all_correct = False
            
            if abs(tax - expected_tax) < 0.01:
                print(f"  ✅ 税额计算正确：{tax} (金额*{0.09})")
            else:
                print(f"  ❌ 税额计算错误：期望={expected_tax}, 实际={tax}")
                all_correct = False
            
            # 验证价税合计
            if abs(amount + tax - total) < 0.01:
                print(f"  ✅ 价税合计验证正确：{amount} + {tax} = {total}")
            else:
                print(f"  ❌ 价税合计验证错误：{amount} + {tax} ≠ {total}")
                all_correct = False
        else:
            print("  ❌ 金额或税额未提取到")
            all_correct = False
        
        # 验证备注信息
        print("\n备注信息验证:")
        if result.get("备注"):
            print(f"  ✅ 备注：{result['备注']}")
            # 检查是否包含关键信息
            remark = result["备注"]
            if "上海虹桥" in remark and "镇江南" in remark and "G1204" in remark:
                print(f"  ✅ 包含车次和站点信息")
            else:
                print(f"  ⚠️  缺少车次或站点信息")
            
            if "孙智明" in remark:
                print(f"  ✅ 包含乘车人姓名")
            else:
                print(f"  ⚠️  缺少乘车人姓名")
        else:
            print("  ❌ 备注未提取到")
        
        # 总结
        print("\n" + "=" * 100)
        if all_correct:
            print("✅ 测试通过！所有关键字段提取正确")
        else:
            print("⚠️  测试完成，部分字段提取有误")
        print("=" * 100)
    
    else:
        print("\n❌ 检测失败：未识别为铁路电子客票")


if __name__ == "__main__":
    test_railway_ticket()
